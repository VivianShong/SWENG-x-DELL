"""
FastAPI application - Main API server.
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
from typing import List

from common import settings, get_logger, RedisClient, KafkaProducerClient
from .schemas import (
    EventRequest,
    EventResponse,
    UserContextResponse,
    HealthResponse,
)
from .dependencies import get_redis_client, get_kafka_producer
from .service import ContextService

logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="User Context Engine API",
    description="Real-time user context tracking and decision engine",
    version="1.0.0",
)

# CORS middleware for browser requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize connections on startup."""
    logger.info("Starting User Context Engine API...")
    logger.info(f"Redis: {settings.REDIS_HOST}:{settings.REDIS_PORT}")
    logger.info(f"Kafka: {settings.KAFKA_BOOTSTRAP_SERVERS}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down API...")


# --- HEALTH CHECK ---

@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check(
    redis_client: RedisClient = Depends(get_redis_client),
    kafka_producer: KafkaProducerClient = Depends(get_kafka_producer),
):
    """
    Health check endpoint.
    """
    redis_ok = False
    kafka_ok = False

    try:
        redis_client.client.ping()
        redis_ok = True
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")

    try:
        # Kafka producer is stateless, just check if it exists
        kafka_ok = kafka_producer._producer is not None
    except Exception as e:
        logger.error(f"Kafka health check failed: {e}")

    return HealthResponse(
        status="healthy" if (redis_ok and kafka_ok) else "degraded",
        service="context-engine-api",
        timestamp=datetime.utcnow().isoformat(),
        redis_connected=redis_ok,
        kafka_connected=kafka_ok,
    )


# --- EVENT INGESTION ---

@app.post("/event", response_model=EventResponse, status_code=status.HTTP_202_ACCEPTED, tags=["Events"])
async def receive_event(
    event: EventRequest,
    kafka_producer: KafkaProducerClient = Depends(get_kafka_producer),
):
    """
    Receive an event from the browser/client and queue it for processing.

    This endpoint accepts events, publishes them to Kafka, and returns immediately.
    The ingestion service processes events asynchronously.
    """
    try:
        # Convert to dict for Kafka
        event_data = event.model_dump()

        # Publish to Kafka (partitioned by user_id for ordering)
        kafka_producer.send_event(
            event=event_data,
            key=event.user_id,
        )

        logger.info(f"Event {event.event_type} from user {event.user_id} queued")

        return EventResponse(
            status="accepted",
            event_id=event.event_id,
            message="Event queued for processing",
        )

    except Exception as e:
        logger.error(f"Failed to queue event: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to queue event",
        )


# --- USER CONTEXT RETRIEVAL ---

@app.get("/context/{user_id}", response_model=UserContextResponse, tags=["Context"])
async def get_user_context(
    user_id: str,
    redis_client: RedisClient = Depends(get_redis_client),
):
    """
    Get the current context for a specific user.

    Returns all behavioral signals, intent classification, and decision flags.
    """
    service = ContextService(redis_client)
    context = service.get_user_context(user_id)

    if not context:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No context found for user {user_id}",
        )

    return context


@app.get("/session/{session_id}/events", response_model=List[dict], tags=["Context"])
async def get_session_events(
    session_id: str,
    redis_client: RedisClient = Depends(get_redis_client),
):
    """
    Get all events for a specific session.

    Useful for debugging and understanding user journeys.
    """
    service = ContextService(redis_client)
    events = service.get_session_events(session_id)

    if not events:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No events found for session {session_id}",
        )

    return events


# --- ROOT ---

@app.get("/", tags=["Info"])
async def root():
    """
    API information.
    """
    return {
        "service": "User Context Engine API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.API_RELOAD,
        log_level=settings.LOG_LEVEL.lower(),
    )
