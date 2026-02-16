"""Rules engine consumer - processes events from Kafka and stores personas in Redis."""

import json
import logging
import os
import time
from kafka import KafkaConsumer
import redis
from rules_engine import RulesEngine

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
            enable_auto_commit=True,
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

def store_persona_in_redis(user_session: str, personas: set) -> None:
    """Store identified personas in Redis."""
    try:
        # Store personas as a JSON string
        redis_client.hset(
            f"user:{user_session}",
            "personas",
            json.dumps(list(personas))
        )
        logger.info(f"Stored personas for session {user_session}: {personas}")
    except Exception as e:
        logger.error(f"Failed to store personas in Redis: {e}")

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

        # Identify personas based on all events for this session
        personas = rules_engine.identify_personas(user_session)

        # Store in Redis if personas identified
        if personas:
            store_persona_in_redis(user_session, personas)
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
            process_event(event)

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
