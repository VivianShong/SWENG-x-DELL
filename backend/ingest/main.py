from fastapi import FastAPI
from kafka import KafkaProducer
from fastapi.middleware.cors import CORSMiddleware
import json
import os
from pydantic import BaseModel
from typing import Optional, Dict, Any
import logging

# Show logs in the Docker console so we can see events coming through
logging.basicConfig(level=logging.INFO)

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

# Receives events from the frontend and forwards them to Kafka
@app.post("/events")
def ingest(event: Event):
    try:
        # Convert validated Event model into a plain dictionary
        event_dict = event.dict()

        logging.info(f"Forwarding event to Kafka: {event_dict}")

        # Send event to the Kafka topic
        producer.send("user-events", event_dict)

        # Force send immediately (no buffering)
        producer.flush()

        return {"status": "ok"}

    except Exception as e:
        logging.error(f"Error forwarding event to Kafka: {e}")
        return {"error": str(e)}
