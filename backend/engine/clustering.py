"""K-means clustering on user_features using monthly p99 baselines.

Baselines: 99th percentile per feature (robust to bot/outlier traffic), stored
           in feature_baselines table, recalculated once per month.

Normalization: value / baseline, clipped to [0, 1].

Clustering: sklearn KMeans, intended to run daily via a background thread.
"""

import logging
import os
from typing import Optional

import numpy as np
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA

from db import KNOWN_CATEGORIES, KNOWN_PRODUCT_CATEGORIES, _slug

logger = logging.getLogger(__name__)

# * In-memory fitted model — populated by run_kmeans(), used by predict_cluster()
_fitted_km: Optional[KMeans] = None
_fitted_baseline_vec: Optional[np.ndarray] = None

_BEHAVIOR_FEATURES = [
    "total_events",
    "dell_click_count",
    "high_value_click_count",
    "gaming_click_count",
    "avg_price",
]

CLUSTER_FEATURES: list[str] = (
    _BEHAVIOR_FEATURES
    + [f"interest_{_slug(c)}" for c in KNOWN_CATEGORIES]
    + [f"pc_interest_{pc}" for pc in KNOWN_PRODUCT_CATEGORIES]
)

N_CLUSTERS = int(os.getenv("KMEANS_N_CLUSTERS", "5"))
_MIN_ROWS = max(N_CLUSTERS, 10)


# ---------------------------------------------------------------------------
# Baselines (monthly, 99th percentile)
# ---------------------------------------------------------------------------

def baselines_are_stale(conn) -> bool:
    """Return True if baselines have never been calculated or are >30 days old."""
    from datetime import datetime, timezone
    with conn.cursor() as cur:
        cur.execute("SELECT MAX(calculated_at) FROM feature_baselines")
        row = cur.fetchone()
    if not row or not row[0]:
        return True
    last = row[0]
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - last).days >= 30


def calculate_baselines(conn) -> dict:
    """Compute 99th-percentile per feature; persist to feature_baselines.

    Returns dict {feature_name: p99_value}, or {} if not enough data.
    Outliers (e.g. bots with extreme view/click counts) are excluded because
    we use p99 instead of MAX.
    """
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM user_features")
        if cur.fetchone()[0] < _MIN_ROWS:
            logger.warning("Not enough rows for baselines (need >= %d)", _MIN_ROWS)
            return {}

        percentile_exprs = ", ".join(
            f"PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY {col}) AS {col}"
            for col in CLUSTER_FEATURES
        )
        cur.execute(f"SELECT {percentile_exprs} FROM user_features")
        row = cur.fetchone()
        col_names = [desc[0] for desc in cur.description]

    baselines = {name: float(val or 0) for name, val in zip(col_names, row)}

    with conn.cursor() as cur:
        cur.execute("DELETE FROM feature_baselines")
        cur.executemany(
            "INSERT INTO feature_baselines (feature_name, p99_value) VALUES (%s, %s)",
            list(baselines.items()),
        )
    conn.commit()
    logger.info("Baselines calculated and saved (%d features)", len(baselines))
    return baselines


def load_baselines(conn) -> dict:
    """Read baselines from DB into memory. Returns {} if none stored yet."""
    with conn.cursor() as cur:
        cur.execute("SELECT feature_name, p99_value FROM feature_baselines")
        rows = cur.fetchall()
    return {name: float(val) for name, val in rows}


# ---------------------------------------------------------------------------
# K-means (daily)
# ---------------------------------------------------------------------------

def run_kmeans(conn, baselines: dict) -> None:
    """Normalize user_features with baselines, cluster, store in user_clusters.

    Replaces all rows in user_clusters on every run.
    Does nothing if baselines are empty or data is insufficient.
    """
    if not baselines:
        logger.warning("No baselines available — skipping K-means")
        return

    with conn.cursor() as cur:
        cols_sql = ", ".join(["user_session"] + CLUSTER_FEATURES)
        cur.execute(f"SELECT {cols_sql} FROM user_features")
        rows = cur.fetchall()

    if len(rows) < _MIN_ROWS:
        logger.warning(
            "Not enough users (%d) to form %d clusters — skipping K-means",
            len(rows), N_CLUSTERS,
        )
        return

    sessions = [r[0] for r in rows]
    X_raw = np.array(
        [[float(v or 0) for v in r[1:]] for r in rows], dtype=np.float64
    )

    # Normalize: divide by p99 baseline, guard zero division, clip to [0, 1]
    baseline_vec = np.array(
        [max(baselines.get(f, 0.0), 1e-9) for f in CLUSTER_FEATURES]
    )
    X = np.clip(X_raw / baseline_vec, 0.0, 1.0)

    km = KMeans(n_clusters=N_CLUSTERS, random_state=42, n_init=10)
    labels = km.fit_predict(X).tolist()

    # * Keep the fitted model in memory for real-time prediction of new users
    global _fitted_km, _fitted_baseline_vec
    _fitted_km = km
    _fitted_baseline_vec = baseline_vec

    # PCA to 2D for visualisation (always on the same normalised matrix)
    n_components = min(2, X.shape[1], X.shape[0])
    pca = PCA(n_components=n_components, random_state=42)
    coords = pca.fit_transform(X)
    # Pad to 2 columns if data has fewer dimensions than 2
    if coords.shape[1] < 2:
        coords = np.hstack([coords, np.zeros((len(coords), 2 - coords.shape[1]))])

    rows = [
        (session, label, float(pc1), float(pc2))
        for session, label, (pc1, pc2) in zip(sessions, labels, coords)
    ]

    with conn.cursor() as cur:
        cur.execute("DELETE FROM user_clusters")
        cur.executemany(
            "INSERT INTO user_clusters (user_session, cluster_id, pc1, pc2) VALUES (%s, %s, %s, %s)",
            rows,
        )
    conn.commit()
    logger.info("K-means + PCA complete: %d users → %d clusters", len(sessions), N_CLUSTERS)


# ---------------------------------------------------------------------------
# * Real-time prediction for new users
# ---------------------------------------------------------------------------

def predict_cluster(user_features: dict, baselines: dict) -> Optional[int]:
    """Predict the nearest K-means cluster for a single user's feature dict.

    Uses the in-memory fitted model from the last run_kmeans() call.
    Returns None if the model hasn't been trained yet.
    """
    if _fitted_km is None or not baselines:
        return None
    row = np.array(
        [[float(user_features.get(f, 0) or 0) for f in CLUSTER_FEATURES]],
        dtype=np.float64,
    )
    bv = np.array([max(baselines.get(f, 0.0), 1e-9) for f in CLUSTER_FEATURES])
    X = np.clip(row / bv, 0.0, 1.0)
    return int(_fitted_km.predict(X)[0])
