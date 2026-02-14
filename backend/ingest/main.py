from fastapi import FastAPI
from kafka import KafkaProducer
from fastapi.middleware.cors import CORSMiddleware
import json
import os
from pydantic import BaseModel
from typing import Optional, Dict, Any

# log msgs so it shows up in docker console when running the container
import logging
logging.basicConfig(level=logging.INFO) 

# defining the shape of incoming event data using Pydantic's BaseModel which ensures that the incoming data is validated and can be easily converted to a dictionary for further processing
class Event(BaseModel):
    event_type: str
    user_id: int
    user_session: str
    event_time: str
    product_id: Optional[int] = None # optional cus not all events will have a product id, for example a login event might not be associated with a specific product
    interaction: Optional[Dict[str, Any]] = None 


app = FastAPI()
# allow frontend to call backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# connects to kafka and automatically converts python dict to json
producer = KafkaProducer(
    bootstrap_servers=os.environ["KAFKA_BOOTSTRAP_SERVER"],
    value_serializer=lambda v: json.dumps(v).encode("utf-8")
)

# Defines a POST endpoint at /events which accepts incoming event data in the form of an Event object, validates it, and then forwards it to the Kafka topic "user-events".
# If the event is successfully sent to Kafka, it returns a status of "ok". If there is an error during the process, it catches the exception and returns an error message.
@app.post("/events") 
def ingest(event: Event):
    try:
        event_dict = event.dict() # converts the Pydantic model instance to a dictionary which can then be easily serialized to JSON and sent to Kafka
        logging.info(f"Forwarding event to Kafka: {event_dict}") # logs event data
        producer.send("user-events", event_dict) # sends the event data to the Kafka topic "user-events"
        producer.flush() 
        return {"status": "ok"}
    except Exception as e:
        logging.error(f"Error forwarding event to Kafka: {e}")
        return {"error": str(e)}
