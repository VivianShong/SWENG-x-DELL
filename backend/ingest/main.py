import secrets
from fastapi import FastAPI, HTTPException, Response, Cookie
from kafka import KafkaProducer
from fastapi.middleware.cors import CORSMiddleware
import json
import os
import uuid
import time
from pydantic import BaseModel
from typing import Optional, Dict, Any
import logging
import redis
import psycopg2
import dotenv

from prometheus_fastapi_instrumentator import Instrumentator

from recommender import ItemItemRecommender

# Show logs in the Docker console so we can see events coming through
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Schema for incoming tracker events (validated automatically by FastAPI)
class Event(BaseModel):
    event_type: str
    user_id: Optional[int]      = None
    user_session: Optional[str] = None
    event_time: str
    # Product-related fields (optional - not all events are product-related)
    product_id: Optional[int] = None
    brand: Optional[str] = None
    price: Optional[float] = None
    category_code: Optional[str] = None
    product_details: Optional[Dict[str, Any]] = None
    # Top-level product category (consumer / business / gaming / enterprise)
    product_category: Optional[str] = None
    # Extra interaction details (e.g. click metadata)
    interaction: Optional[Dict[str, Any]] = None
    recommendation: Optional[str] = "off"


app = FastAPI()

# Module-level recommender instance — trained lazily from the DB on first use
_recommender = ItemItemRecommender()

# Instrumentor for Prometheus
Instrumentator().instrument(app).expose(app)


def _train_recommender() -> None:
    """Fetch buy events with k-means cluster assignments and (re-)train the recommender."""
    conn = _get_pg()
    if not conn:
        logger.warning("Cannot train recommender: PostgreSQL not available")
        return
    try:
        with conn.cursor() as cur:
            # LEFT JOIN so buy events without a cluster assignment are still included
            cur.execute("""
                SELECT re.user_id, re.product_id, uc.cluster_id
                FROM raw_events re
                LEFT JOIN user_clusters uc ON uc.user_session = re.user_session
                WHERE re.event_type = 'buy'
                  AND re.user_id IS NOT NULL
                  AND re.product_id IS NOT NULL
            """)
            rows = cur.fetchall()

        buy_events = [(int(r[0]), int(r[1])) for r in rows]
        cluster_events = [
            (int(r[0]), int(r[1]), int(r[2])) for r in rows if r[2] is not None
        ]
        _recommender.train(buy_events, cluster_events=cluster_events or None)
    except Exception as exc:
        logger.error("Failed to train recommender: %s", exc)


# Allow frontend (different port) to call this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load environment variables from .env file
dotenv.load_dotenv()

# Connect to Kafka and automatically serialize dicts to JSON
producer = KafkaProducer(
    bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVER"),
    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    # * Route messages by user_session so all events for a session land on the same partition
    key_serializer=lambda k: k.encode("utf-8") if k else None,
    # * Performance tuning: batch up to 5ms or 32KB before sending
    linger_ms=5,
    batch_size=32768,
    # * Compress batches to reduce network overhead
    compression_type="gzip",
    # * Only wait for the leader to acknowledge — no need for full ISR in single-node dev
    acks=1,
)

# Connect to Redis for reading personas
redis_host = os.getenv("REDIS_HOST", "redis")
redis_password = os.getenv("REDIS_PASSWORD") or None
redis_port = int(os.getenv("REDIS_PORT", "6379"))

try:
    redis_client = redis.Redis(
        host=redis_host,
        password=redis_password,
        port=redis_port,
        decode_responses=True
    )
    redis_client.ping()
    logger.info(f"Connected to Redis at {redis_host}:{redis_port}")
except Exception as e:
    logger.error(f"Failed to connect to Redis: {e}")
    redis_client = None

# ---------------------------------------------------------------------------
# Cluster summary helpers
# ---------------------------------------------------------------------------

_KNOWN_CATEGORIES = [
    "electronics.accessories", "electronics.desktop", "electronics.laptop",
    "electronics.monitor", "electronics.server", "electronics.workstation",
]

_KNOWN_PRODUCT_CATEGORIES = ["consumer", "business", "gaming", "enterprise"]

def _cat_slug(cat: str) -> str:
    return cat.replace(".", "_").replace("-", "_")

_INTEREST_COLS = [f"interest_{_cat_slug(c)}" for c in _KNOWN_CATEGORIES]
_PC_INTEREST_COLS = [f"pc_interest_{pc}" for pc in _KNOWN_PRODUCT_CATEGORIES]


def _compute_and_cache_cluster_presets(conn) -> dict:
    """Derive filter presets from cluster affinity data and cache them in Redis.

    Mirrors the logic in engine/main.py::_compute_cluster_filter_presets so the
    ingest service can re-initialise missing presets without waiting for the
    engine's 24-hour clustering job to run again.
    """
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT rule_name, value FROM recommendation_rules")
            rules = {name: float(val) for name, val in cur.fetchall()}
    except Exception:
        rules = {}

    dell_threshold   = rules.get("dell_affinity_threshold",   0.3)
    high_price       = rules.get("high_price_threshold",      2000.0)
    low_price        = rules.get("low_price_threshold",       500.0)
    gaming_threshold = rules.get("gaming_affinity_threshold", 0.4)

    interest_sql = ", ".join(f"AVG(uf.{col}) AS {col}" for col in _INTEREST_COLS)

    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT
                uc.cluster_id,
                AVG(uf.avg_price) AS avg_price,
                AVG(uf.dell_click_count::float   / NULLIF(uf.total_events::float, 0)) AS dell_affinity,
                AVG(uf.gaming_click_count::float / NULLIF(uf.total_events::float, 0)) AS gaming_affinity,
                {interest_sql}
            FROM user_clusters uc
            JOIN user_features uf ON uc.user_session = uf.user_session
            GROUP BY uc.cluster_id
        """)
        col_names = [d[0] for d in cur.description]
        cluster_rows = cur.fetchall()

    cluster_stats = {str(r[0]): dict(zip(col_names, r)) for r in cluster_rows}

    with conn.cursor() as cur:
        cur.execute("""
            SELECT uc.cluster_id, re.product_category, COUNT(*) AS cnt
            FROM user_clusters uc
            JOIN raw_events re ON uc.user_session = re.user_session
            WHERE re.product_category IS NOT NULL
            GROUP BY uc.cluster_id, re.product_category
            ORDER BY uc.cluster_id, cnt DESC
        """)
        pc_rows = cur.fetchall()

    dominant_category: dict = {}
    for cluster_id, product_category, _cnt in pc_rows:
        cid = str(cluster_id)
        if cid not in dominant_category:
            dominant_category[cid] = product_category

    presets: Dict[str, Any] = {}
    for cid, cd in cluster_stats.items():
        avg_price       = float(cd.get("avg_price")        or 0)
        dell_affinity   = float(cd.get("dell_affinity")    or 0)
        gaming_affinity = float(cd.get("gaming_affinity")  or 0)

        cat_scores = [
            (cat, float(cd.get(f"interest_{_cat_slug(cat)}") or 0))
            for cat in _KNOWN_CATEGORIES
        ]
        cat_scores.sort(key=lambda x: x[1], reverse=True)
        top_category = cat_scores[0][0] if cat_scores and cat_scores[0][1] > 0 else "all"

        product_category = "gaming" if gaming_affinity > gaming_threshold else dominant_category.get(cid, "consumer")
        top_brand        = "dell"   if dell_affinity   > dell_threshold   else "all"

        if avg_price > high_price:
            sort_order = "price-desc"
        elif 0 < avg_price < low_price:
            sort_order = "price-asc"
        else:
            sort_order = "default"

        preset = {
            "productCategory": product_category,
            "categoryCode":    top_category,
            "brand":           top_brand,
            "sortOrder":       sort_order,
        }
        presets[cid] = preset

        if redis_client:
            try:
                redis_client.set(f"cluster_filters:{cid}", json.dumps(preset))
            except Exception as e:
                logger.warning("Failed to cache preset for cluster %s: %s", cid, e)

    logger.info("Computed and cached filter presets for %d clusters", len(presets))
    return presets


def _compute_cluster_summaries(cur) -> dict:
    """Return per-cluster summaries: top categories, brands, price tier, product categories."""
    # Load baselines for normalisation (used for category-code scoring only)
    cur.execute("SELECT feature_name, p99_value FROM feature_baselines")
    baselines = {r[0]: float(r[1]) for r in cur.fetchall()}

    interest_sql = ", ".join(f"AVG(uf.{col}) AS {col}" for col in _INTEREST_COLS)
    pc_interest_sql = ", ".join(f"AVG(uf.{col}) AS {col}" for col in _PC_INTEREST_COLS)

    cur.execute(f"""
        SELECT
            uc.cluster_id,
            AVG(uf.avg_price) AS avg_price,
            {interest_sql},
            {pc_interest_sql}
        FROM user_clusters uc
        JOIN user_features uf ON uc.user_session = uf.user_session
        GROUP BY uc.cluster_id
        ORDER BY uc.cluster_id
    """)
    col_names = [d[0] for d in cur.description]
    rows = cur.fetchall()

    # Brand distribution from raw_events — actual brand column, not a proxy
    cur.execute("""
        SELECT uc.cluster_id, re.brand, COUNT(*) AS cnt
        FROM user_clusters uc
        JOIN raw_events re ON uc.user_session = re.user_session
        WHERE re.brand IS NOT NULL AND re.brand != ''
        GROUP BY uc.cluster_id, re.brand
        ORDER BY uc.cluster_id, cnt DESC
    """)
    brand_totals: Dict[str, int] = {}
    brand_counts: Dict[str, Dict[str, int]] = {}
    for b_cid, brand, cnt in cur.fetchall():
        key = str(b_cid)
        brand_totals[key] = brand_totals.get(key, 0) + cnt
        brand_counts.setdefault(key, {})[brand] = cnt

    summaries: Dict[str, Any] = {}

    for row in rows:
        cd = dict(zip(col_names, row))
        cid = str(cd["cluster_id"])

        # Category-code distribution — normalise by p99 baseline
        cat_scores = []
        for col, cat in zip(_INTEREST_COLS, _KNOWN_CATEGORIES):
            raw = float(cd.get(col) or 0)
            baseline = max(float(baselines.get(col) or 1), 1e-9)
            score = round(min(raw / baseline, 1.0), 2)
            if score > 0:
                cat_scores.append([cat, score])
        cat_scores.sort(key=lambda x: x[1], reverse=True)

        # Product category distribution — proportion within the cluster
        # (avoids p99 baseline making cluster averages look near-zero)
        total_pc = sum(float(cd.get(col) or 0) for col in _PC_INTEREST_COLS)
        pc_scores = []
        if total_pc > 0:
            for col, pc in zip(_PC_INTEREST_COLS, _KNOWN_PRODUCT_CATEGORIES):
                raw = float(cd.get(col) or 0)
                if raw > 0:
                    pc_scores.append([pc, round(raw / total_pc, 2)])
        pc_scores.sort(key=lambda x: x[1], reverse=True)

        # Brand distribution — real proportions from raw_events
        total_brand = brand_totals.get(cid, 0)
        top_brands: list = []
        if total_brand > 0:
            top_brands = sorted(
                [[b, round(cnt / total_brand, 2)] for b, cnt in brand_counts.get(cid, {}).items()],
                key=lambda x: x[1],
                reverse=True,
            )[:4]

        # Price tier
        avg_price = float(cd.get("avg_price") or 0)
        baseline_price = max(float(baselines.get("avg_price") or 1500), 1e-9)
        price_score = round(min(avg_price / baseline_price, 1.0), 2)
        if avg_price < 500:
            tier = "budget"
        elif avg_price < 1500:
            tier = "mid-range"
        elif avg_price < 3000:
            tier = "premium"
        else:
            tier = "enterprise"
        top_price_tiers = [[tier, price_score]] if avg_price > 0 else []

        summaries[cid] = {
            "top_categories": cat_scores[:3],
            "product_categories": pc_scores,
            "top_brands": top_brands,
            "top_price_tiers": top_price_tiers,
            "avg_price": round(avg_price, 2),
        }

    return summaries


# Read-only PostgreSQL connection for serving cluster/dashboard data
_pg_host = os.getenv("POSTGRES_HOST", "postgres")
_pg_user = os.getenv("POSTGRES_USER", "postgres")
_pg_password = os.getenv("POSTGRES_PASSWORD") or None
_pg_db = os.getenv("POSTGRES_DB", "postgres")

def _connect_pg():
    conn = psycopg2.connect(
        host=_pg_host, dbname=_pg_db, user=_pg_user, password=_pg_password
    )
    conn.autocommit = True  # prevents InFailedSqlTransaction on read-only endpoints
    return conn

try:
    pg_client = _connect_pg()
    logger.info("Connected to PostgreSQL at %s", _pg_host)
except Exception as e:
    logger.error("Failed to connect to PostgreSQL: %s", e)
    pg_client = None


def _get_pg():
    """Return a healthy pg connection, reconnecting if needed."""
    global pg_client
    try:
        if pg_client is None or pg_client.closed:
            pg_client = _connect_pg()
            logger.info("Reconnected to PostgreSQL")
        # Quick liveness check
        with pg_client.cursor() as _cur:
            _cur.execute("SELECT 1")
    except Exception:
        try:
            pg_client = _connect_pg()
            logger.info("Re-established PostgreSQL connection")
        except Exception as e:
            logger.error("Failed to reconnect to PostgreSQL: %s", e)
            pg_client = None
    return pg_client

# Receives events from the frontend and forwards them to Kafka
def _parse_user_session_cookie(value: str | None) -> tuple[str | None, int | None]:
    """Parse the combined 'user_session' cookie value '{user_id}:{session_id}'.

    Returns (session_id, user_id) or (None, None) if the value is missing/malformed.
    """
    if not value:
        return None, None
    try:
        user_id_str, session_id = value.split(":", 1)
        return session_id, int(user_id_str)
    except ValueError:
        return None, None


@app.post("/events")
def ingest(
    event: Event,
    user_session: str | None = Cookie(default=None),
):
    session_id, user_id = _parse_user_session_cookie(user_session)

    if session_id is None or user_id is None:
        raise HTTPException(status_code=401, detail="Missing or invalid user_session cookie")

    ingest_start = time.time()

    try:
        # Convert validated Event model into a plain dictionary
        event_dict = event.dict()
        event_dict["user_session"] = session_id
        event_dict["user_id"] = user_id

        logger.info(f"Forwarding event to Kafka: {event_dict}")

        # * Send event keyed by user_session — guarantees same session always hits same partition
        kafka_send_start = time.time()
        producer.send("user-events", key=event.user_session, value=event_dict)
        kafka_send_duration = (time.time() - kafka_send_start) * 1000

        total_duration = (time.time() - ingest_start) * 1000
        logger.info(f"Event ingested in {total_duration:.2f}ms (Kafka send: {kafka_send_duration:.2f}ms)")

        return {"status": "ok"}

    except Exception as e:
        logging.error(f"Error forwarding event to Kafka: {e}")
        return {"error": str(e)}


# GET endpoint to retrieve personas for a user session
@app.get("/personas/{user_session}")
def get_personas(user_session: str):
    """Get identified personas for a user session."""
    import time

    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis connection not available")

    try:
        # Measure Redis read latency
        redis_start = time.time()
        personas_json = redis_client.hget(f"user:{user_session}", "personas")
        redis_latency_ms = (time.time() - redis_start) * 1000

        logger.info(f"Redis read latency: {redis_latency_ms:.2f}ms (session: {user_session})")

        if personas_json:
            personas = json.loads(personas_json)
            return {
                "user_session": user_session,
                "personas": personas,
                "count": len(personas),
                "cache_latency_ms": round(redis_latency_ms, 2)
            }
        else:
            return {
                "user_session": user_session,
                "personas": [],
                "count": 0,
                "message": "No personas identified yet or session not found",
                "cache_latency_ms": round(redis_latency_ms, 2)
            }
    except Exception as e:
        logger.error(f"Error retrieving personas: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# GET endpoint to retrieve full user summary with statistics
@app.get("/summary/{user_session}")
def get_summary(user_session: str):
    """Get full user summary including personas and statistics from Redis."""
    import time

    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis connection not available")

    try:
        redis_key = f"user:{user_session}"

        # Measure Redis read latency
        redis_start = time.time()

        # Get all data for the session (personas, stats, user_id, last_updated)
        data = redis_client.hgetall(redis_key)

        redis_latency_ms = (time.time() - redis_start) * 1000
        logger.info(f"Redis read latency (summary): {redis_latency_ms:.2f}ms (session: {user_session})")

        if not data or "personas" not in data:
            raise HTTPException(
                status_code=404,
                detail=f"Session '{user_session}' not found or no data available"
            )

        # Parse stored data
        personas = json.loads(data.get("personas", "[]"))
        stats = json.loads(data.get("stats", "{}"))
        user_id = data.get("user_id")
        last_updated = float(data.get("last_updated", 0))

        return {
            "user_session": user_session,
            "user_id": int(user_id) if user_id else None,
            "personas": personas,
            "total_personas": len(personas),
            "statistics": {
                "total_events": stats.get("total_events", 0),
                "brand_distribution": stats.get("brand_distribution", {}),
                "category_distribution": stats.get("category_distribution", {}),
                "total_product_value_viewed": stats.get("total_product_value_viewed", 0),
                "high_value_products_viewed": stats.get("high_value_products_viewed", 0),
                "average_product_price": stats.get("average_product_price", 0),
                "energy_joules_total": stats.get("energy_joules_total", 0),
                "co2_grams_total": stats.get("co2_grams_total", 0),
                "recommendation_on_clicks": stats.get("recommendation_on_clicks", 0),
                "recommendation_off_clicks": stats.get("recommendation_off_clicks", 0),
                "estimated_energy_per_click_joules": stats.get("estimated_energy_per_click_joules", 0.05),
                "estimated_co2_per_click_grams": stats.get("estimated_co2_per_click_grams", 0.0025),
                "sustainability_history": stats.get("sustainability_history", [])
            },
            "last_updated": last_updated,
            "cache_latency_ms": round(redis_latency_ms, 2)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# GET endpoint to list all user sessions
@app.get("/sessions")
def get_sessions():
    """Get all active user sessions with their summaries."""
    import time

    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis connection not available")

    try:
        redis_start = time.time()

        # Scan for all user session keys
        session_keys = redis_client.keys("user:*")

        sessions = []
        for key in session_keys:
            user_session = key.removeprefix("user:")
            data = redis_client.hgetall(key)

            # if not data or "personas" not in data:
            if not data:
                continue

            personas = json.loads(data.get("personas", "[]"))
            stats = json.loads(data.get("stats", "{}"))
            user_id = data.get("user_id")
            last_updated = float(data.get("last_updated", 0))
            cluster_id_raw = data.get("cluster_id")
            cluster_id = int(cluster_id_raw) if cluster_id_raw is not None else None

            sessions.append({
                "user_session": user_session,
                "user_id": int(user_id) if user_id and user_id != "None" else None,
                "cluster_id": cluster_id,
                "personas": personas,
                "total_personas": len(personas),
                "statistics": {
                    "total_events": stats.get("total_events", 0),
                    "brand_distribution": stats.get("brand_distribution", {}),
                    "category_distribution": stats.get("category_distribution", {}),
                    "total_product_value_viewed": stats.get("total_product_value_viewed", 0),
                    "high_value_products_viewed": stats.get("high_value_products_viewed", 0),
                    "average_product_price": stats.get("average_product_price", 0),
                    "energy_joules_total": stats.get("energy_joules_total", 0),
                    "co2_grams_total": stats.get("co2_grams_total", 0),
                    "recommendation_on_clicks": stats.get("recommendation_on_clicks", 0),
                    "recommendation_off_clicks": stats.get("recommendation_off_clicks", 0),
                    "estimated_energy_per_click_joules": stats.get("estimated_energy_per_click_joules", 0.05),
                    "estimated_co2_per_click_grams": stats.get("estimated_co2_per_click_grams", 0.0025),
                    "sustainability_history": stats.get("sustainability_history", [])
                },
                "last_updated": last_updated
            })

        # Filter out sessions with null user_id
        sessions = [s for s in sessions if s["user_id"] is not None]

        # Group sessions by user_id
        grouped: Dict[str, Any] = {}
        for session in sessions:
            uid = str(session["user_id"]) if session["user_id"] is not None else "unknown"
            if uid not in grouped:
                grouped[uid] = {
                    "user_id": session["user_id"],
                    "sessions": [],
                    "total_sessions": 0
                }
            grouped[uid]["sessions"].append(session)
            grouped[uid]["total_sessions"] += 1

        # Sort each user's sessions by most recently updated
        for uid in grouped:
            grouped[uid]["sessions"].sort(key=lambda s: s["last_updated"], reverse=True)

        users = list(grouped.values())
        # Sort users by most recently active session
        users.sort(key=lambda u: u["sessions"][0]["last_updated"], reverse=True)

        redis_latency_ms = (time.time() - redis_start) * 1000
        logger.info(f"Retrieved {len(sessions)} sessions for {len(users)} users in {redis_latency_ms:.2f}ms")

        return {
            "users": users,
            "total_users": len(users),
            "total_sessions": len(sessions),
            "cache_latency_ms": round(redis_latency_ms, 2)
        }

    except Exception as e:
        logger.error(f"Error retrieving sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# GET endpoint to return PCA-reduced cluster assignments for dashboard visualisation
@app.get("/clusters")
def get_clusters():
    """Return all user cluster assignments with PCA 2D coordinates."""
    conn = _get_pg()
    if not conn:
        raise HTTPException(status_code=503, detail="PostgreSQL connection not available")

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT user_session, cluster_id, pc1, pc2
                FROM user_clusters
                ORDER BY cluster_id, user_session
            """)
            rows = cur.fetchall()

        if not rows:
            return {"points": [], "total_users": 0, "n_clusters": 0, "cluster_sizes": {}, "cluster_summaries": {}, "cluster_names": {}, "cluster_filters": {}}

        points = [
            {"user_session": r[0], "cluster_id": r[1], "pc1": float(r[2] or 0), "pc2": float(r[3] or 0)}
            for r in rows
        ]

        cluster_sizes: Dict[str, int] = {}
        for p in points:
            key = str(p["cluster_id"])
            cluster_sizes[key] = cluster_sizes.get(key, 0) + 1

        try:
            with conn.cursor() as summary_cur:
                summaries = _compute_cluster_summaries(summary_cur)
        except Exception as summary_err:
            logger.warning("Could not compute cluster summaries: %s", summary_err)
            summaries = {}

        # Load persisted cluster names and filter presets from Redis
        cluster_names: Dict[str, str] = {}
        cluster_filters_map: Dict[str, Any] = {}
        if redis_client:
            for cid in cluster_sizes:
                name = redis_client.get(f"cluster:{cid}:name")
                if name:
                    cluster_names[cid] = name
                preset_json = redis_client.get(f"cluster_filters:{cid}")
                if preset_json:
                    cluster_filters_map[cid] = json.loads(preset_json)

        # If any cluster is missing a preset (e.g. Redis was flushed after restart),
        # compute them on the fly from the DB so the dashboard never shows stale defaults.
        missing = [cid for cid in cluster_sizes if cid not in cluster_filters_map]
        if missing:
            try:
                computed = _compute_and_cache_cluster_presets(conn)
                for cid, preset in computed.items():
                    if cid not in cluster_filters_map:
                        cluster_filters_map[cid] = preset
            except Exception as preset_err:
                logger.warning("Could not auto-compute cluster presets: %s", preset_err)

        return {
            "points": points,
            "total_users": len(points),
            "n_clusters": len(cluster_sizes),
            "cluster_sizes": cluster_sizes,
            "cluster_summaries": summaries,
            "cluster_names": cluster_names,
            "cluster_filters": cluster_filters_map,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error fetching clusters: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


# GET endpoint to return cluster-based filter presets for a user session
@app.get("/preferences/{user_session}")
def get_preferences(user_session: str):
    """Return filter presets (categoryCode, brand, sortOrder) derived from the user's cluster."""
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis connection not available")

    try:
        cluster_id = redis_client.hget(f"user:{user_session}", "cluster_id")

        default_filters = {"productCategory": "all", "categoryCode": "all", "brand": "all", "sortOrder": "default"}

        if cluster_id is None:
            return {"user_session": user_session, "cluster_id": None, "filters": default_filters, "is_default_cluster": True}

        preset_json = redis_client.get(f"cluster_filters:{cluster_id}")
        filters = json.loads(preset_json) if preset_json else default_filters

        return {"user_session": user_session, "cluster_id": int(cluster_id), "filters": filters, "is_default_cluster": redis_client.hget(f"user:{user_session}", "cluster_id") is None}
    except Exception as e:
        logger.error(f"Error retrieving preferences for {user_session}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# PUT endpoint to save cluster name and/or filter preset
@app.put("/clusters/{cluster_id}/config")
def save_cluster_config(cluster_id: int, body: Dict[str, Any]):
    """Persist cluster name and filter presets to Redis."""
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis connection not available")
    try:
        name = body.get("name")
        filters = body.get("filters")
        if name is not None:
            redis_client.set(f"cluster:{cluster_id}:name", str(name))
        if filters is not None:
            redis_client.set(f"cluster_filters:{cluster_id}", json.dumps(filters))
        return {"cluster_id": cluster_id, "status": "saved"}
    except Exception as e:
        logger.error("Error saving cluster config for %d: %s", cluster_id, e)
        raise HTTPException(status_code=500, detail=str(e))


# GET endpoint to return purchase (and view) counts per product for frontend sorting
@app.get("/product-stats")
def get_product_stats():
    """Return event counts per product_id, used by frontend for popularity sorting."""
    conn = _get_pg()
    if not conn:
        raise HTTPException(status_code=503, detail="PostgreSQL connection not available")
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    product_id,
                    COUNT(*) FILTER (WHERE event_type IN ('buy', 'purchase')) AS purchases,
                    COUNT(*) FILTER (WHERE event_type = 'cart')              AS carts,
                    COUNT(*)                                                  AS total_events
                FROM raw_events
                WHERE product_id IS NOT NULL
                GROUP BY product_id
                ORDER BY purchases DESC, carts DESC
            """)
            rows = cur.fetchall()
        return {
            "stats": [
                {"product_id": r[0], "purchases": r[1], "carts": r[2], "total_events": r[3]}
                for r in rows
            ]
        }
    except Exception as e:
        logger.error("Error fetching product stats: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


# GET endpoint to retrieve all recommendation rules
@app.get("/recommendation-rules")
def get_recommendation_rules():
    """Return all recommendation rules as a list."""
    conn = _get_pg()
    if not conn:
        raise HTTPException(status_code=503, detail="PostgreSQL connection not available")
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT rule_name, value, description FROM recommendation_rules ORDER BY rule_name")
            rows = cur.fetchall()
        return {
            "rules": [
                {"rule_name": r[0], "value": float(r[1]), "description": r[2]}
                for r in rows
            ]
        }
    except Exception as e:
        logger.error("Error fetching recommendation rules: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


# PUT endpoint to update a single recommendation rule value
@app.put("/recommendation-rules/{rule_name}")
def update_recommendation_rule(rule_name: str, body: Dict[str, Any]):
    """Update the value of a recommendation rule."""
    conn = _get_pg()
    if not conn:
        raise HTTPException(status_code=503, detail="PostgreSQL connection not available")
    value = body.get("value")
    if value is None:
        raise HTTPException(status_code=400, detail="'value' field is required")
    try:
        float(value)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="'value' must be a number")
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE recommendation_rules SET value = %s, updated_at = NOW() WHERE rule_name = %s RETURNING rule_name",
                (float(value), rule_name),
            )
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail=f"Rule '{rule_name}' not found")
        # autocommit=True — no explicit commit needed
        return {"rule_name": rule_name, "value": float(value), "status": "updated"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error updating recommendation rule %s: %s", rule_name, e)
        raise HTTPException(status_code=500, detail=str(e))


# Health check endpoint
@app.get("/health")
def health_check():
    """Health check endpoint."""
    redis_status = "connected" if redis_client else "disconnected"

    return {
        "status": "healthy",
        "service": "ingestion",
        "redis": redis_status,
        "kafka": "connected"
    }

# GET endpoint to receive recommended products for user
@app.get("/recommendations/{user_id}")
def get_recommendations(user_id: str):
    conn = _get_pg()
    if not conn:
        raise HTTPException(status_code=503, detail="PostgreSQL connection not available")
    try:
        # Retrain if never trained or stale (default 24 h, set via RECOMMENDER_RETRAIN_HOURS)
        if _recommender.is_stale():
            _train_recommender()

        with conn.cursor() as cur:
            # Products this user has already bought
            cur.execute(
                "SELECT DISTINCT product_id FROM raw_events "
                "WHERE event_type = 'buy' AND user_id = %s AND product_id IS NOT NULL",
                (int(user_id),),
            )
            bought = [row[0] for row in cur.fetchall()]

            # Most recent k-means cluster for this user (via their latest session)
            cur.execute("""
                SELECT uc.cluster_id
                FROM user_clusters uc
                JOIN raw_events re ON re.user_session = uc.user_session
                WHERE re.user_id = %s
                ORDER BY re.event_time DESC
                LIMIT 1
            """, (int(user_id),))
            row = cur.fetchone()
            cluster_id = int(row[0]) if row else None

        recommendations = _recommender.recommend(bought, cluster_id=cluster_id, n=3)
        return {"recommendations": recommendations}

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error fetching recommendations: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


# POST endpoint to retrain the recommender model from the latest buy events
@app.post("/recommendations/retrain")
def retrain_recommender():
    try:
        _train_recommender()
        return {"status": "ok", "trained": _recommender.is_trained}
    except Exception as e:
        logger.error("Error retraining recommender: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

class NewSessionRequest(BaseModel):
    user_id: Optional[int] = None


@app.post("/new-session")
def new_session(response: Response, body: NewSessionRequest = None, user_session: str | None = Cookie(default=None)):
    """Return the existing session if valid, otherwise create a new one.

    Cookie format: '{user_id}:{session_id}'.
    If the caller supplies an existing user_id in the body it is reused so
    the user's history is preserved across session resets.
    """
    existing_session_id, existing_user_id = _parse_user_session_cookie(user_session)

    # Reuse the existing session if it is still alive in Redis
    if existing_session_id and redis_client:
        try:
            if redis_client.exists(f"user:{existing_session_id}"):
                return {"status": "success", "message": "Session already active", "session_id": existing_session_id}
        except Exception as e:
            logger.warning("Redis check failed in new-session, will create fresh session: %s", e)

    session_id = str(uuid.uuid4())
    user_id = (body.user_id if body and body.user_id else None) or existing_user_id or secrets.randbits(63)

    response.set_cookie(
        key="user_session",
        value=f"{user_id}:{session_id}",
        httponly=False,  # Must be readable by JavaScript for tracker.js
        # samesite="lax",
        # secure=False
    )

    if redis_client:
        try:
            redis_key = f"user:{session_id}"

            default_stats = {
                "total_events": 0,
                "brand_distribution": {},
                "category_distribution": {},
                "total_product_value_viewed": 0,
                "high_value_products_viewed": 0,
                "average_product_price": 0
            }

            redis_client.hset(redis_key, mapping={
                "user_id": user_id,
                "personas": json.dumps([]),
                "stats": json.dumps(default_stats),
                "last_updated": time.time()
            })

            redis_client.persist(redis_key)  # No expiry — session lives indefinitely
            logger.info(f"Initialized new session in Redis: {session_id} (user_id={user_id})")
        except Exception as e:
            logger.error(f"Error initializing session in Redis: {e}")
            raise HTTPException(status_code=500, detail="Failed to initialize session in Redis")
    else:
        raise HTTPException(status_code=503, detail="Redis connection not available to initialize session")

    return {"status": "success", "message": "Session created", "session_id": session_id}


@app.get("/check-session")
def check_session(user_session: str | None = Cookie(default=None)):
    """Check if the user has an active session cookie and validate it against Redis."""
    session_id, user_id = _parse_user_session_cookie(user_session)

    if not session_id:
        raise HTTPException(status_code=401, detail="No active session cookie found")

    if redis_client:
        try:
            if not redis_client.exists(f"user:{session_id}"):
                raise HTTPException(status_code=401, detail="Session expired or invalid in backend")
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Redis error during session check: {e}")
            raise HTTPException(status_code=500, detail="Internal server error verifying session")

    return {"status": "active", "session_id": session_id}