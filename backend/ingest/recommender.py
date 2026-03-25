"""
Item-item collaborative filtering recommender with k-means cluster blending.

Training data: buy events only (view/cart/other events are ignored).

Scoring:
  - Item-item CF score: cosine similarity over the shared user-purchase matrix
  - Cluster popularity score: fraction of users in the same k-means cluster
    who bought each product (drawn from user_clusters in the DB)
  - Final score: cf_weight * CF + (1 - cf_weight) * cluster_popularity
    (cluster blending is skipped when no cluster assignment is available)

Staleness: the model exposes is_stale() so the caller can retrain after a
configurable interval (default 24 h, overridden via RECOMMENDER_RETRAIN_HOURS).
"""

import logging
import os
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)

_RETRAIN_HOURS = int(os.getenv("RECOMMENDER_RETRAIN_HOURS", "24"))


class ItemItemRecommender:
    """
    Hybrid recommender combining item-item CF and k-means cluster popularity.

    Call train() with buy events (and optionally cluster assignments), then
    call recommend() per request.
    """

    def __init__(self) -> None:
        self._item_similarity: Optional[np.ndarray] = None
        self._product_to_idx: Dict[int, int] = {}
        self._idx_to_product: Dict[int, int] = {}
        # cluster_id -> {product_id -> popularity_score in [0, 1]}
        self._cluster_popularity: Dict[int, Dict[int, float]] = {}
        self._trained: bool = False
        self._trained_at: Optional[datetime] = None

    @property
    def is_trained(self) -> bool:
        return self._trained

    def is_stale(self, max_age_hours: int = _RETRAIN_HOURS) -> bool:
        """Return True if never trained or trained more than max_age_hours ago."""
        if not self._trained_at:
            return True
        age = datetime.now(timezone.utc) - self._trained_at
        return age.total_seconds() > max_age_hours * 3600

    def train(
        self,
        buy_events: List[Tuple[int, int]],
        cluster_events: Optional[List[Tuple[int, int, int]]] = None,
    ) -> None:
        """
        Build the item-item similarity matrix and cluster popularity table.

        Args:
            buy_events: list of (user_id, product_id) from all buy events.
            cluster_events: optional list of (user_id, product_id, cluster_id)
                — the same buy events annotated with the buyer's k-means cluster.
                Used to compute per-cluster product popularity for blending.
        """
        if not buy_events:
            logger.warning("No buy events available — recommender not trained")
            return

        users = list({e[0] for e in buy_events})
        products = list({e[1] for e in buy_events})

        if len(products) < 2:
            logger.warning(
                "Only %d distinct product(s) in buy events — need at least 2 to train",
                len(products),
            )
            return

        user_to_idx = {u: i for i, u in enumerate(users)}
        self._product_to_idx = {p: i for i, p in enumerate(products)}
        self._idx_to_product = {i: p for p, i in self._product_to_idx.items()}

        n_users = len(users)
        n_products = len(products)

        # Binary user-item matrix (rows = users, cols = products)
        user_item = np.zeros((n_users, n_products), dtype=np.float32)
        for user_id, product_id in buy_events:
            user_item[user_to_idx[user_id], self._product_to_idx[product_id]] = 1.0

        # L2-normalised item-user matrix → cosine similarity via dot product
        item_matrix = user_item.T
        norms = np.linalg.norm(item_matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self._item_similarity = (item_matrix / norms) @ (item_matrix / norms).T

        # Per-cluster product popularity from k-means cluster assignments
        self._cluster_popularity = {}
        if cluster_events:
            raw_counts: Dict[int, Dict[int, int]] = {}
            cluster_buyers: Dict[int, set] = {}

            for user_id, product_id, cluster_id in cluster_events:
                if cluster_id is None:
                    continue
                if cluster_id not in raw_counts:
                    raw_counts[cluster_id] = {}
                    cluster_buyers[cluster_id] = set()
                raw_counts[cluster_id][product_id] = (
                    raw_counts[cluster_id].get(product_id, 0) + 1
                )
                cluster_buyers[cluster_id].add(user_id)

            for cluster_id, product_counts in raw_counts.items():
                n_buyers = max(len(cluster_buyers[cluster_id]), 1)
                self._cluster_popularity[cluster_id] = {
                    pid: count / n_buyers for pid, count in product_counts.items()
                }

        self._trained = True
        self._trained_at = datetime.now(timezone.utc)
        logger.info(
            "Recommender trained: %d events, %d products, %d users, %d clusters with popularity data",
            len(buy_events),
            n_products,
            len(users),
            len(self._cluster_popularity),
        )

    def recommend(
        self,
        bought_product_ids: List[int],
        cluster_id: Optional[int] = None,
        n: int = 3,
        cf_weight: float = 0.7,
    ) -> List[int]:
        """
        Return the top-N recommended products for a user.

        When cluster_id is provided and cluster popularity data exists, the
        final score blends CF similarity (cf_weight) with cluster-level
        popularity (1 - cf_weight).  Falls back to pure CF when cluster
        information is unavailable.

        Args:
            bought_product_ids: products the user has already purchased.
            cluster_id: user's k-means cluster (from user_clusters table).
            n: number of recommendations to return.
            cf_weight: weight given to CF score vs cluster popularity [0, 1].

        Returns:
            Ordered list of recommended product IDs (highest score first).
        """
        if not self._trained or self._item_similarity is None:
            return []

        bought_set = set(bought_product_ids)
        cf_scores: Dict[int, float] = {}

        for product_id in bought_product_ids:
            if product_id not in self._product_to_idx:
                continue
            idx = self._product_to_idx[product_id]
            for other_idx, sim_score in enumerate(self._item_similarity[idx]):
                if sim_score <= 0:
                    continue
                other_product = self._idx_to_product[other_idx]
                if other_product in bought_set:
                    continue
                cf_scores[other_product] = cf_scores.get(other_product, 0.0) + float(sim_score)

        # Blend with cluster popularity when a cluster assignment is available
        if cluster_id is not None and cluster_id in self._cluster_popularity:
            cluster_pop = self._cluster_popularity[cluster_id]
            candidates = (set(cf_scores) | set(cluster_pop)) - bought_set

            max_cf = max(cf_scores.values(), default=1.0) or 1.0
            max_pop = max(cluster_pop.values(), default=1.0) or 1.0

            blended: Dict[int, float] = {
                pid: cf_weight * (cf_scores.get(pid, 0.0) / max_cf)
                + (1.0 - cf_weight) * (cluster_pop.get(pid, 0.0) / max_pop)
                for pid in candidates
            }

            if not blended:
                return []
            return sorted(blended, key=blended.__getitem__, reverse=True)[:n]

        # Pure CF fallback
        if not cf_scores:
            return []
        return sorted(cf_scores, key=cf_scores.__getitem__, reverse=True)[:n]
