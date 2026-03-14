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

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Event(BaseModel):
    event_type: str
    user_id: int
    user_session: str
    event_time: str
    product_id: Optional[int] = None
    brand: Optional[str] = None
    price: Optional[float] = None
    category_code: Optional[str] = None
    product_details: Optional[Dict[str, Any]] = None
    interaction: Optional[Dict[str, Any]] = None
    recommendation: Optional[str] = "off"

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

dotenv.load_dotenv()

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

@app.post("/events")
def ingest(event: Event):
    import time
    ingest_start = time.time()

    try:
        event_dict = event.dict()
        logger.info(f"Forwarding event to Kafka: {event_dict}")

        kafka_send_start = time.time()
        producer.send("user-events", event_dict)
        producer.flush()
        kafka_send_duration = (time.time() - kafka_send_start) * 1000

        total_duration = (time.time() - ingest_start) * 1000
        logger.info(f"Event ingested in {total_duration:.2f}ms (Kafka send: {kafka_send_duration:.2f}ms)")

        return {"status": "ok"}

    except Exception as e:
        logging.error(f"Error forwarding event to Kafka: {e}")
        return {"error": str(e)}

@app.get("/personas/{user_session}")
def get_personas(user_session: str):
    import time

    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis connection not available")

    try:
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

@app.get("/summary/{user_session}")
def get_summary(user_session: str):
    import time

    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis connection not available")

    try:
        redis_key = f"user:{user_session}"
        redis_start = time.time()
        data = redis_client.hgetall(redis_key)
        redis_latency_ms = (time.time() - redis_start) * 1000

        logger.info(f"Redis read latency (summary): {redis_latency_ms:.2f}ms (session: {user_session})")

        if not data or "personas" not in data:
            raise HTTPException(
                status_code=404,
                detail=f"Session '{user_session}' not found or no data available"
            )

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

@app.get("/sessions")
def get_sessions():
    import time

    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis connection not available")

    try:
        redis_start = time.time()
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
            cluster_id_raw = data.get("cluster_id")
            cluster_id = int(cluster_id_raw) if cluster_id_raw is not None else None

            sessions.append({
                "user_session": user_session,
                "user_id": int(user_id) if user_id else None,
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

        for uid in grouped:
            grouped[uid]["sessions"].sort(key=lambda s: s["last_updated"], reverse=True)

        users = list(grouped.values())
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

@app.get("/health")
def health_check():
    redis_status = "connected" if redis_client else "disconnected"

    return {
        "status": "healthy",
        "service": "ingestion",
        "redis": redis_status,
        "kafka": "connected"
    }