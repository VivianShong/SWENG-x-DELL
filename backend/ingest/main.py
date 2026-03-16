from fastapi import FastAPI, HTTPException
from kafka import KafkaProducer
from fastapi.middleware.cors import CORSMiddleware
import json
import os
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import logging
import redis
import psycopg2
import dotenv

# Show logs in the Docker console so we can see events coming through
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Schema for incoming tracker events (validated automatically by FastAPI)
class Event(BaseModel):
    event_type: str
    user_id: int
    user_session: str
    event_time: str
    # Product-related fields (optional - not all events are product-related)
    product_id: Optional[int] = None
    brand: Optional[str] = None
    price: Optional[float] = None
    category_code: Optional[str] = None
    product_details: Optional[Dict[str, Any]] = None
    # Extra interaction details (e.g. click metadata)
    interaction: Optional[Dict[str, Any]] = None


app = FastAPI()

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

def _cat_slug(cat: str) -> str:
    return cat.replace(".", "_").replace("-", "_")

_INTEREST_COLS = [f"interest_{_cat_slug(c)}" for c in _KNOWN_CATEGORIES]


def _compute_cluster_summaries(cur) -> dict:
    """Return per-cluster summaries: top categories, brands, price tier."""
    # Load baselines for normalisation
    cur.execute("SELECT feature_name, p99_value FROM feature_baselines")
    baselines = {r[0]: float(r[1]) for r in cur.fetchall()}

    interest_sql = ", ".join(f"AVG(uf.{col}) AS {col}" for col in _INTEREST_COLS)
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
        ORDER BY uc.cluster_id
    """)
    col_names = [d[0] for d in cur.description]
    summaries: Dict[str, Any] = {}

    for row in cur.fetchall():
        cd = dict(zip(col_names, row))
        cid = str(cd["cluster_id"])

        # Top categories — normalise by p99 baseline, keep those with score > 0
        cat_scores = []
        for col, cat in zip(_INTEREST_COLS, _KNOWN_CATEGORIES):
            raw = float(cd.get(col) or 0)
            baseline = max(float(baselines.get(col) or 1), 1e-9)
            score = round(min(raw / baseline, 1.0), 2)
            if score > 0:
                cat_scores.append([cat, score])
        cat_scores.sort(key=lambda x: x[1], reverse=True)

        # Top brands — dell affinity and gaming affinity
        top_brands = []
        dell = round(min(float(cd.get("dell_affinity") or 0), 1.0), 2)
        gaming = round(min(float(cd.get("gaming_affinity") or 0), 1.0), 2)
        if dell > 0.05:
            top_brands.append(["dell", dell])
        if gaming > 0.05:
            top_brands.append(["gaming", gaming])
        top_brands.sort(key=lambda x: x[1], reverse=True)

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
            "top_brands": top_brands,
            "top_price_tiers": top_price_tiers,
        }

    return summaries


# Read-only PostgreSQL connection for serving cluster/dashboard data
_pg_host = os.getenv("POSTGRES_HOST", "postgres")
_pg_user = os.getenv("POSTGRES_USER", "postgres")
_pg_password = os.getenv("POSTGRES_PASSWORD") or None
_pg_db = os.getenv("POSTGRES_DB", "postgres")

try:
    pg_client = psycopg2.connect(
        host=_pg_host, dbname=_pg_db, user=_pg_user, password=_pg_password
    )
    logger.info("Connected to PostgreSQL at %s", _pg_host)
except Exception as e:
    logger.error("Failed to connect to PostgreSQL: %s", e)
    pg_client = None

# Receives events from the frontend and forwards them to Kafka
@app.post("/events")
def ingest(event: Event):
    import time
    ingest_start = time.time()

    try:
        # Convert validated Event model into a plain dictionary
        event_dict = event.dict()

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
                "average_product_price": stats.get("average_product_price", 0)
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

            if not data or "personas" not in data:
                continue

            personas = json.loads(data.get("personas", "[]"))
            stats = json.loads(data.get("stats", "{}"))
            user_id = data.get("user_id")
            last_updated = float(data.get("last_updated", 0))

            sessions.append({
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
                    "average_product_price": stats.get("average_product_price", 0)
                },
                "last_updated": last_updated
            })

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
    if not pg_client:
        raise HTTPException(status_code=503, detail="PostgreSQL connection not available")

    try:
        # Reconnect if the connection was lost
        if pg_client.closed:
            raise HTTPException(status_code=503, detail="PostgreSQL connection closed")

        with pg_client.cursor() as cur:
            cur.execute("""
                SELECT user_session, cluster_id, pc1, pc2
                FROM user_clusters
                ORDER BY cluster_id, user_session
            """)
            rows = cur.fetchall()

        if not rows:
            return {"points": [], "total_users": 0, "n_clusters": 0, "cluster_sizes": {}, "cluster_summaries": {}}

        points = [
            {"user_session": r[0], "cluster_id": r[1], "pc1": float(r[2] or 0), "pc2": float(r[3] or 0)}
            for r in rows
        ]

        cluster_sizes: Dict[str, int] = {}
        for p in points:
            key = str(p["cluster_id"])
            cluster_sizes[key] = cluster_sizes.get(key, 0) + 1

        try:
            with pg_client.cursor() as summary_cur:
                summaries = _compute_cluster_summaries(summary_cur)
        except Exception as summary_err:
            logger.warning("Could not compute cluster summaries: %s", summary_err)
            summaries = {}

        return {
            "points": points,
            "total_users": len(points),
            "n_clusters": len(cluster_sizes),
            "cluster_sizes": cluster_sizes,
            "cluster_summaries": summaries,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error fetching clusters: %s", e)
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

# Manual product mapping dictionary
RECOMMENDATIONS = {
    1: [7, 8],   # Inspiron 15 -> Wireless KB+Mouse, Docking Station (budget laptop accessories)
    2: [8, 5],   # XPS 13 Plus -> Docking Station, 4K Monitor (ultrabook users want a desk setup)
    3: [9],      # Alienware Aurora Desktop -> Alienware Curved Monitor (gaming ecosystem match)
    4: [7, 8],   # Latitude 7440 Business -> Wireless KB+Mouse, Docking Station (business desk setup)
    5: [2, 6],   # UltraSharp 4K Monitor -> XPS 13 Plus, Precision Workstation (monitor buyers need a machine)
    6: [5, 7],   # Precision Workstation -> 4K Monitor, Wireless KB+Mouse (workstation needs peripherals)
    7: [8, 5],   # Wireless KB+Mouse -> Docking Station, 4K Monitor (accessory bundle upsell)
    8: [5, 7],   # Docking Station -> 4K Monitor, Wireless KB+Mouse (desk setup completion)
    9: [3],      # Alienware Monitor -> Alienware Aurora Desktop (gaming brand pairing)
    10: [6, 8],  # PowerEdge Server -> Precision Workstation, Docking Station (enterprise environment)
}

# GET endpoint to receive recommended products for user
@app.get("/recommendations/{user_id}")
def get_recommendations(user_id: str):
    if not pg_client:
        raise HTTPException(status_code=503, detail="PostgreSQL connection not available")
    try:
        # Reconnect if the connection was lost
        if pg_client.closed:
            raise HTTPException(status_code=503, detail="PostgreSQL connection closed")
        
        with pg_client.cursor() as cur:
            cur.execute("""
                SELECT product_id
                FROM raw_events
                WHERE event_type = 'buy' AND user_id = %s
                ORDER BY event_time desc
                LIMIT 10;
            """, (user_id,))
            # Returns iterator with tuple for each column
            rows = cur.fetchall()

            # Calculates recommended product based on last 10 events
            user_recs = {}
            for row in rows:
                if row[0] in RECOMMENDATIONS:
                    for rec in RECOMMENDATIONS[row[0]]:
                        if rec not in user_recs:
                            user_recs[rec] = 1
                        else:
                            user_recs[rec] += 1
            
            # Check if nothing recommended
            if not user_recs:
                return {"recommendations": []}

            # Return top three recommended products
            top_recs = sorted(user_recs, key=user_recs.get, reverse=True)[:3]
            return {"recommendations": top_recs}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error fetching recommendations: %s", e)
        raise HTTPException(status_code=500, detail=str(e))
