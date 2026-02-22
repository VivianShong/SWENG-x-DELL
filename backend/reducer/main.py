# Reducer service: consumes events from Kafka and produces session state

from kafka import KafkaConsumer
import json
import redis
from datetime import datetime
import time
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

logger.info(f"Reducer starting...")
KAFKA_SERVER = os.environ.get("KAFKA_BOOTSTRAP_SERVER", "localhost:9092")


logger.info(f"Attempting to connect to Redis...")

# Fetch Redis details
host = os.getenv("REDIS_HOST", "localhost")
password = os.getenv("REDIS_PASSWORD")

# Connect to Redis server
REDIS_SERVER = redis.Redis(host=host, password=password, port="6379", decode_responses=True)

# Test connection
redis_connection = False
for attempt in range(1, 6):
        try:
            if REDIS_SERVER.ping():
                redis_connection = True
                break
        except Exception as e:
            print(f"Could not connect to Redis for reason {e} - Attempt {attempt}/5")
            time.sleep(1)
if not redis_connection:
    raise RuntimeError("Could not connect to Redis server!")

consumer = KafkaConsumer(
    "user-events",
    bootstrap_servers=KAFKA_SERVER,
    value_deserializer=lambda m: json.loads(m.decode("utf-8")),
    auto_offset_reset="latest",
    enable_auto_commit=True
)

logger.info("Reducer listening for events...")

# In-memory session storage
# TODO: Implement Redis here
sessions = {}

def update_session(event):
    session_id = event.get("user_session")
    user_id = event.get("user_id")
    event_type = event.get("event_type")
    timestamp = event.get("event_time", datetime.utcnow().isoformat())

    # Ignore malformed events
    if not session_id:
        logger.warning("Event missing session_id, skipping")
        return


    # Create new session if needed
    # TODO: Update required stats (include normalized things and whatnot)
    if session_id not in sessions:
        sessions[session_id] = {
            "session_id": session_id,
            "user_id": user_id,
            "session_start_time": timestamp,
            "last_event_at": timestamp,
            "event_count": 0,

            # Category tracking
            "dell_clicks": 0,
            "gaming_clicks": 0,
            "high_value_clicks": 0,

            # Product price tracking
            "last_product_prices": [],
            "avg_price_last_20": None
        }

    s = sessions[session_id]


    # Update general session info
    s["last_event_at"] = timestamp
    s["event_count"] += 1

    if event_type == "click":
        s["total_clicks"] += 1

    if event.get("brand", "").lower() == "dell":
        s["dell_clicks"] += 1
    # CHECK THIS: if "gaming" in event.get("product_details", {}).get("description", "").lower()
    if event_type == "view" and event.get("category_code") == "gaming":
        s["gaming_clicks"] += 1
    elif event_type == "hover":
        s["total_hovers"] += 1
    elif event_type == "search":
        s["total_searches"] += 1

    # Track product prices
    price = event.get("price")

    # Define high-value-customer threshold
    # TEMPORARY -> SHOULD BE PERCENTILE BASED
    HIGH_VALUE_THRESHOLD = 2000

    # Any event containing price is product-related
    if price is not None:
        s["last_product_prices"].append(price)
        if price > HIGH_VALUE_THRESHOLD:
            s["high_value_clicks"] += 1
        # Keep only last 20 viewed products
        if len(s["last_product_prices"]) > 20:
            s["last_product_prices"].pop(0)

        prices = s["last_product_prices"]
        s["avg_price_last_20"] = sum(prices) / len(prices)

    # Log updated session state
    logger.info(
        "Updated session %s | events=%d | avg_price_last_20=%s",
        session_id,
        s["event_count"],
        s["avg_price_last_20"]
    )



# Main consumer loop
for message in consumer:
    event = message.value
    logger.info("\nReceived event:", event)
    update_session(event)
