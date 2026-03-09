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
    value_serializer=lambda v: json.dumps(v).encode("utf-8")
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

        # Send event to the Kafka topic
        kafka_send_start = time.time()
        producer.send("user-events", event_dict)

        # Force send immediately (no buffering)
        producer.flush()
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
            return {"points": [], "total_users": 0, "n_clusters": 0, "cluster_sizes": {}}

        points = [
            {"user_session": r[0], "cluster_id": r[1], "pc1": float(r[2] or 0), "pc2": float(r[3] or 0)}
            for r in rows
        ]

        cluster_sizes: Dict[str, int] = {}
        for p in points:
            key = str(p["cluster_id"])
            cluster_sizes[key] = cluster_sizes.get(key, 0) + 1

        return {
            "points": points,
            "total_users": len(points),
            "n_clusters": len(cluster_sizes),
            "cluster_sizes": cluster_sizes,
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
