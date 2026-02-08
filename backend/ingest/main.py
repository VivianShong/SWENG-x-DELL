from fastapi import FastAPI
from kafka import KafkaProducer
from fastapi.middleware.cors import CORSMiddleware
import json
import os

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

producer = KafkaProducer(
    bootstrap_servers=os.environ["KAFKA_BOOTSTRAP_SERVER"],
    value_serializer=lambda v: json.dumps(v).encode("utf-8")
)

@app.post("/events")
def ingest(event: dict):
    producer.send("user-events", event)
    return {"status": "ok"}
