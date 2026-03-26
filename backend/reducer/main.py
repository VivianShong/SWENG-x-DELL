# Reducer service: consumes events from Kafka and produces session state

from kafka import KafkaConsumer
import json
import redis
from datetime import datetime
import time
import os
import logging

class Reducer:
    def __init__(self):
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

        self.logger.info(f"Reducer starting...")
        self.KAFKA_SERVER = os.environ.get("KAFKA_BOOTSTRAP_SERVER", "localhost:9092")

        self.logger.info(f"Attempting to connect to Redis...")

        # Fetch Redis details
        host = os.getenv("REDIS_HOST", "localhost")
        password = os.getenv("REDIS_PASSWORD")
        # Connect to Redis server
        port = int(os.getenv("REDIS_PORT_HOST", os.getenv("REDIS_PORT", "6379")))
        self.REDIS_SERVER = redis.Redis(host=host, password=password, port=port, decode_responses=True)

        # Test connection
        redis_connection = False
        for attempt in range(1, 6):
                try:
                    if self.REDIS_SERVER.ping():
                        redis_connection = True
                        break
                except Exception as e:
                    print(f"Could not connect to Redis for reason {e} - Attempt {attempt}/5")
                    time.sleep(1)
        if not redis_connection:
            raise RuntimeError("Could not connect to Redis server!")

        # Set up Kafka connection

        # I'm getting 'kafka.errors.NoBrokersAvailable: NoBrokersAvailable' when I run the test-suite
        # Commented so that the other functionality of the reducer can be tested independent of this problem
        """
        self.consumer = KafkaConsumer(
            "user-events",
            bootstrap_servers=self.KAFKA_SERVER,
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            auto_offset_reset="latest",
            enable_auto_commit=True
        )
        """
        # Log reducer set up
        self.logger.info("Reducer listening for events...")
        # self.consume_events()

    def update_session(self, event):
        session_id = event.get("user_session")
        user_id = event.get("user_id")
        event_type = event.get("event_type")
        timestamp = event.get("event_time", datetime.utcnow().isoformat())

        # Ignore malformed events
        if not session_id:
            self.logger.warning("Event missing session_id, skipping")
            return


        # Create new session if needed
        INITIAL_SESSION_STATE = {
                "session_id": session_id,
                "user_id": user_id,
                "session_start_time": timestamp,
                "last_event_at": timestamp,

                # Counters
                "event_count": 0,
                "click_count": 0,
                "hover_count": 0,
                "search_count": 0,

                # Category tracking
                "dell_clicks": 0,
                "gaming_clicks": 0,
                "high_value_clicks": 0,

                # Product price tracking
                "product_prices_total": 0,
                "product_count": 0
            }

        # Initialize entry if it does not exist already
        if self.REDIS_SERVER.hsetnx(session_id, "session_id", session_id) == 1:
            self.REDIS_SERVER.hset(session_id, mapping=INITIAL_SESSION_STATE)

        # Setup a pipeline to buffer requests to Redis
        pipe = self.REDIS_SERVER.pipeline()

        # Update general session info
        pipe.hset(session_id, "last_event_at", timestamp)
        pipe.hincrby(session_id, "event_count", 1)

        # Update click counts
        if event_type == "click":
            pipe.hincrby(session_id, "click_count", 1)
        if event.get("brand", "").lower() == "dell":
            pipe.hincrby(session_id, "dell_clicks", 1)

        # Update view, hover, and search counts
        if (event_type == "view" and event.get("category_code") == "gaming") or ("gaming" in event.get("product_details", {}).get("description", "").lower()):
            pipe.hincrby(session_id, "gaming_clicks", 1)
        elif event_type == "hover":
            pipe.hincrby(session_id, "hover_count", 1)
        elif event_type == "search":
            pipe.hincrby(session_id, "search_count", 1)

        # Define high-value-customer threshold
        # TEMPORARY -> SHOULD BE PERCENTILE BASED
        HIGH_VALUE_THRESHOLD = 2000

        # Track product prices
        price = event.get("price")
        # Any event containing price is product-related
        if price is not None:
            pipe.hincrbyfloat(session_id, "product_prices_total", price)
            pipe.hincrby(session_id, "product_count", 1)
            if price > HIGH_VALUE_THRESHOLD:
                pipe.hincrby(session_id, "high_value_clicks", 1)
        pipe.execute()

        # Log updated session state
        self.logger.info(
            "Updated session %s | events=%d | avg_price_last_20=%s",
            session_id,
            self.REDIS_SERVER.hget(session_id, "event_count"),
            self.REDIS_SERVER.hget(session_id, "avg_price_last_20")
        )

    def consume_events(self):
        # Main consumer loop
        for message in self.consumer:
            event = message.value
            self.logger.info("\nReceived event:", event)
            self.update_session(event)
