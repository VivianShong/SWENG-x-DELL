"""Rules engine consumer - processes events from Kafka and stores personas in Redis."""

import hashlib
import json
import logging
import os
import time
from kafka import KafkaConsumer
import redis
from rules_engine import RulesEngine

DEDUP_TTL_SECONDS = 86400  # 24 hours

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Rules Engine
rules_engine = RulesEngine()

# Connect to Redis
redis_host = os.getenv("REDIS_HOST", "localhost")
redis_password = os.getenv("REDIS_PASSWORD") or None
redis_port = int(os.getenv("REDIS_PORT", "6379"))

logger.info(f"Connecting to Redis at {redis_host}:{redis_port}")

# Retry logic for Redis connection
redis_client = None
for attempt in range(1, 6):
    try:
        redis_client = redis.Redis(
            host=redis_host,
            password=redis_password,
            port=redis_port,
            decode_responses=True
        )
        if redis_client.ping():
            logger.info("Successfully connected to Redis")
            break
    except Exception as e:
        logger.error(f"Redis connection attempt {attempt}/5 failed: {e}")
        if attempt < 5:
            time.sleep(2)
        else:
            raise Exception("Failed to connect to Redis after 5 attempts")

# Connect to Kafka
kafka_server = os.getenv("KAFKA_BOOTSTRAP_SERVER", "kafka:9092")
logger.info(f"Connecting to Kafka at {kafka_server}")

# Create Kafka consumer with retry logic
consumer = None
for attempt in range(1, 6):
    try:
        consumer = KafkaConsumer(
            "user-events",
            bootstrap_servers=kafka_server,
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            auto_offset_reset="earliest",
            enable_auto_commit=False,
            group_id="rules-engine-group"
        )
        logger.info("Successfully connected to Kafka")
        break
    except Exception as e:
        logger.error(f"Kafka connection attempt {attempt}/5 failed: {e}")
        if attempt < 5:
            time.sleep(2)
        else:
            raise Exception("Failed to connect to Kafka after 5 attempts")

def event_fingerprint(event: dict) -> str:
    """Return a deterministic fingerprint for an event."""
    event_id = event.get("event_id")
    if event_id:
        return str(event_id)
    key = f"{event.get('user_session')}:{event.get('event_type')}:{event.get('event_time')}:{event.get('product_id')}"
    return hashlib.sha256(key.encode()).hexdigest()


def is_duplicate(fingerprint: str) -> bool:
    """Return True if this event was already processed. Uses atomic SET NX."""
    dedup_key = f"processed:{fingerprint}"
    was_set = redis_client.set(dedup_key, "1", nx=True, ex=DEDUP_TTL_SECONDS)
    return was_set is None


def update_user_stats_in_redis(user_session: str, event: dict, personas: set) -> None:
    """Incrementally update user stats in Redis."""
    try:
        redis_key = f"user:{user_session}"

        # Get existing stats or initialize
        existing_stats = redis_client.hget(redis_key, "stats")
        if existing_stats:
            stats = json.loads(existing_stats)
        else:
            stats = {
                "total_events": 0,
                "event_count": 0,
                "dell_clicks": 0,
                "high_value_clicks": 0,
                "gaming_clicks": 0,
                "brand_distribution": {},
                "category_distribution": {},
                "total_product_value_viewed": 0,
                "high_value_products_viewed": 0,
                "user_id": event.get("user_id")
            }

        # Increment stats with new event
        stats["total_events"] += 1
        stats["event_count"] = stats["total_events"]

        # Update brand distribution
        brand = event.get("brand", "unknown")
        stats["brand_distribution"][brand] = stats["brand_distribution"].get(brand, 0) + 1
        if brand == "dell":
            stats["dell_clicks"] = stats.get("dell_clicks", 0) + 1

        # Update category distribution
        category = event.get("category_code", "unknown")
        stats["category_distribution"][category] = stats["category_distribution"].get(category, 0) + 1

        # Update value stats
        price = event.get("price", 0)
        stats["total_product_value_viewed"] += price
        if price > 2000:
            stats["high_value_products_viewed"] += 1
            stats["high_value_clicks"] = stats.get("high_value_clicks", 0) + 1

        description = (event.get("product_details") or {}).get("description", "").lower()
        if "gaming" in description or "gaming" in category.lower():
            stats["gaming_clicks"] = stats.get("gaming_clicks", 0) + 1

        # Calculate average (derived field)
        stats["average_product_price"] = (
            stats["total_product_value_viewed"] / stats["total_events"]
            if stats["total_events"] > 0 else 0
        )

        # Store updated stats and personas in Redis
        redis_client.hset(redis_key, mapping={
            "personas": json.dumps(list(personas)),
            "stats": json.dumps(stats),
            "user_id": str(event.get("user_id")),
            "last_updated": time.time()
        })

        logger.info(f"Updated stats for session {user_session}: {stats['total_events']} events, personas: {personas}")
    except Exception as e:
        logger.error(f"Failed to update stats in Redis: {e}")

def process_event(event: dict) -> None:
    """Process a single event through the rules engine."""
    try:
        # Calculate end-to-end latency if event_time is present
        event_time_str = event.get("event_time")
        if event_time_str:
            from datetime import datetime
            try:
                event_time = datetime.fromisoformat(event_time_str.replace('Z', '+00:00'))
                process_time = datetime.now(event_time.tzinfo)
                latency_ms = (process_time - event_time).total_seconds() * 1000
                logger.info(f"Event latency: {latency_ms:.2f}ms (event created → engine processing)")
            except Exception:
                pass  # If timestamp parsing fails, continue without latency

        user_session = event.get("user_session")
        if not user_session:
            logger.warning("Event missing user_session, skipping")
            return

        # Add event to rules engine
        rules_engine.add_event(event)

        # Update stats in Redis (incremental update)
        update_user_stats_in_redis(user_session, event, set())

        # Read updated stats and identify personas
        updated_stats_raw = redis_client.hget(f"user:{user_session}", "stats")
        user_stats = json.loads(updated_stats_raw) if updated_stats_raw else {}
        personas = rules_engine.identify_personas(user_stats)

        # Persist personas now that we have them
        redis_client.hset(f"user:{user_session}", "personas", json.dumps(list(personas)))

        if personas:
            logger.info(f"Session {user_session}: Identified personas {personas}")
        else:
            logger.debug(f"Session {user_session}: No personas identified yet")

    except Exception as e:
        logger.error(f"Error processing event: {e}")

def main():
    """Main consumer loop."""
    logger.info("Rules engine started - listening for events...")

    event_count = 0
    start_time = time.time()

    try:
        for message in consumer:
            event = message.value
            event_count += 1

            # Log every 10 events for throughput monitoring
            if event_count % 10 == 0:
                elapsed = time.time() - start_time
                throughput = event_count / elapsed
                logger.info(f"Throughput: {throughput:.2f} events/sec ({event_count} events processed)")

            logger.info(f"Received event: {event}")
            fingerprint = event_fingerprint(event)
            if is_duplicate(fingerprint):
                logger.info(f"Skipping duplicate event {fingerprint}")
                consumer.commit()
                continue
            process_event(event)
            consumer.commit()

    except KeyboardInterrupt:
        logger.info("Shutting down rules engine...")
    except Exception as e:
        logger.error(f"Fatal error in consumer loop: {e}")
        raise
    finally:
        consumer.close()
        redis_client.close()
        logger.info("Rules engine stopped")

if __name__ == "__main__":
    main()
