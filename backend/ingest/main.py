from fastapi import FastAPI, HTTPException
from kafka import KafkaProducer
from fastapi.middleware.cors import CORSMiddleware
import json
import os
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import logging
import redis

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

# Connect to Kafka and automatically serialize dicts to JSON
producer = KafkaProducer(
    bootstrap_servers=os.environ["KAFKA_BOOTSTRAP_SERVER"],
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
    """Get full user summary including personas and statistics.

    Note: This returns stored personas from Redis. Statistics are computed
    by the rules engine and would need to be stored separately to be available here.
    """
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis connection not available")

    try:
        personas_json = redis_client.hget(f"user:{user_session}", "personas")

        if personas_json:
            personas = json.loads(personas_json)

            # For now, return basic summary
            # To include full statistics, the engine would need to store them in Redis
            return {
                "user_session": user_session,
                "personas": personas,
                "total_personas": len(personas)
            }
        else:
            raise HTTPException(
                status_code=404,
                detail=f"Session '{user_session}' not found or no personas identified yet"
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving summary: {e}")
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
