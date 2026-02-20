# Reducer service: consumes events from Kafka and produces session state

from kafka import KafkaConsumer
import json
from datetime import datetime
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

logger.info(f"Reducer starting...")
KAFKA_SERVER = os.environ.get("KAFKA_BOOTSTRAP_SERVER", "localhost:9092")

consumer = KafkaConsumer(
    "user-events",
    bootstrap_servers=KAFKA_SERVER,
    value_deserializer=lambda m: json.loads(m.decode("utf-8")),
    auto_offset_reset="latest",
    enable_auto_commit=True
)

logger.info("Reducer listening for events...")

# In-memory session storage
sessions = {}

def update_session(event):
    session_id = event.get("user_session")
    user_id = event.get("user_id")
    event_type = event.get("event_type")
    timestamp = event.get("event_time", datetime.utcnow().isoformat())

    if session_id not in sessions:
        sessions[session_id] = {
            "session_id": session_id,
            "user_id": user_id,
            "session_start_time": timestamp,
            "last_event_at": timestamp,
            "event_count": 0,
            "total_clicks": 0,
            "total_hovers": 0,
            "total_searches": 0
        }

    s = sessions[session_id]

    s["last_event_at"] = timestamp
    s["event_count"] += 1

    if event_type == "click":
        s["total_clicks"] += 1
    elif event_type == "hover":
        s["total_hovers"] += 1
    elif event_type == "search":
        s["total_searches"] += 1

    logger.info("\nUpdated Session State:")
    logger.info(json.dumps(s, indent=2))


for message in consumer:
    event = message.value
    logger.info("\nReceived event:", event)
    update_session(event)
