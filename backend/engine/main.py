"""Rules engine consumer - processes events from Kafka and stores personas in Redis."""

import json
import logging
import os
import time
from datetime import datetime
from kafka import KafkaConsumer
import redis
from rules_engine import RulesEngine

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

rules_engine = RulesEngine()

redis_host = os.getenv("REDIS_HOST", "localhost")
redis_password = os.getenv("REDIS_PASSWORD") or None
redis_port = int(os.getenv("REDIS_PORT", "6379"))

logger.info(f"Connecting to Redis at {redis_host}:{redis_port}")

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

kafka_server = os.getenv("KAFKA_BOOTSTRAP_SERVER", "kafka:9092")
logger.info(f"Connecting to Kafka at {kafka_server}")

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

def minute_bucket(timestamp_str: str) -> str:
    try:
        dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
    except Exception:
        dt = datetime.utcnow()
    return dt.strftime("%H:%M")

def update_user_stats_in_redis(user_session: str, event: dict, personas: set) -> None:
    try:
        redis_key = f"user:{user_session}"

        AVG_ENERGY_PER_CLICK_JOULES = 0.05
        CO2_GRAMS_PER_CLICK = 0.0025

        existing_stats = redis_client.hget(redis_key, "stats")
        if existing_stats:
            stats = json.loads(existing_stats)
        else:
            stats = {
                "total_events": 0,
                "brand_distribution": {},
                "category_distribution": {},
                "total_product_value_viewed": 0,
                "high_value_products_viewed": 0,
                "user_id": event.get("user_id"),
                "energy_joules_total": 0,
                "co2_grams_total": 0,
                "recommendation_on_clicks": 0,
                "recommendation_off_clicks": 0,
                "estimated_energy_per_click_joules": AVG_ENERGY_PER_CLICK_JOULES,
                "estimated_co2_per_click_grams": CO2_GRAMS_PER_CLICK,
                "sustainability_history": []
            }

        stats["total_events"] += 1

        brand = event.get("brand", "unknown")
        stats["brand_distribution"][brand] = stats["brand_distribution"].get(brand, 0) + 1

        category = event.get("category_code", "unknown")
        stats["category_distribution"][category] = stats["category_distribution"].get(category, 0) + 1

        price = event.get("price", 0) or 0
        stats["total_product_value_viewed"] += price
        if price > 2000:
            stats["high_value_products_viewed"] += 1

        recommendation = (event.get("recommendation") or "off").lower()
        if recommendation == "on":
            stats["recommendation_on_clicks"] += 1
        else:
            stats["recommendation_off_clicks"] += 1

        stats["energy_joules_total"] += AVG_ENERGY_PER_CLICK_JOULES
        stats["co2_grams_total"] += CO2_GRAMS_PER_CLICK

        stats["average_product_price"] = (
            stats["total_product_value_viewed"] / stats["total_events"]
            if stats["total_events"] > 0 else 0
        )

        bucket = minute_bucket(event.get("event_time", ""))
        history = stats.get("sustainability_history", [])

        if history and history[-1]["time"] == bucket:
            history[-1]["energy"] = round(stats["energy_joules_total"], 4)
            history[-1]["co2"] = round(stats["co2_grams_total"], 4)
            history[-1]["total_events"] = stats["total_events"]
            history[-1]["recommendation_on_clicks"] = stats["recommendation_on_clicks"]
            history[-1]["recommendation_off_clicks"] = stats["recommendation_off_clicks"]
        else:
            history.append({
                "time": bucket,
                "energy": round(stats["energy_joules_total"], 4),
                "co2": round(stats["co2_grams_total"], 4),
                "total_events": stats["total_events"],
                "recommendation_on_clicks": stats["recommendation_on_clicks"],
                "recommendation_off_clicks": stats["recommendation_off_clicks"]
            })

        stats["sustainability_history"] = history[-40:]

        redis_client.hset(redis_key, mapping={
            "personas": json.dumps(list(personas)),
            "stats": json.dumps(stats),
            "user_id": str(event.get("user_id")),
            "last_updated": time.time()
        })

        logger.info(
            f"Updated stats for session {user_session}: "
            f"{stats['total_events']} events, "
            f"{stats['energy_joules_total']:.4f} J, "
            f"{stats['co2_grams_total']:.4f} g CO2, personas: {personas}"
        )
    except Exception as e:
        logger.error(f"Failed to update stats in Redis: {e}")

def process_event(event: dict) -> None:
    try:
        event_time_str = event.get("event_time")
        if event_time_str:
            try:
                event_time = datetime.fromisoformat(event_time_str.replace('Z', '+00:00'))
                process_time = datetime.now(event_time.tzinfo)
                latency_ms = (process_time - event_time).total_seconds() * 1000
                logger.info(f"Event latency: {latency_ms:.2f}ms (event created → engine processing)")
            except Exception:
                pass

        user_session = event.get("user_session")
        if not user_session:
            logger.warning("Event missing user_session, skipping")
            return

        rules_engine.add_event(event)
        personas = rules_engine.identify_personas(user_session)
        update_user_stats_in_redis(user_session, event, personas)

        if personas:
            logger.info(f"Session {user_session}: Identified personas {personas}")
        else:
            logger.debug(f"Session {user_session}: No personas identified yet")

    except Exception as e:
        logger.error(f"Error processing event: {e}")

def main():
    logger.info("Rules engine started - listening for events...")

    event_count = 0
    start_time = time.time()

    try:
        for message in consumer:
            event = message.value
            event_count += 1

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