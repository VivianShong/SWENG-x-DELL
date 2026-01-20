"""
Kafka/Redpanda client wrappers for event streaming.
"""
import json
from typing import Optional, Dict, Any, Callable
from kafka import KafkaProducer, KafkaConsumer
from kafka.errors import KafkaError
from .config import settings
from .logger import get_logger

logger = get_logger(__name__)


class KafkaProducerClient:
    """
    Kafka producer for publishing events.
    """
    def __init__(self):
        self._producer: Optional[KafkaProducer] = None
        self.connect()

    def connect(self):
        """Establish Kafka producer connection."""
        try:
            self._producer = KafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS.split(','),
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                acks='all',  # Wait for all replicas to acknowledge
                retries=3,
                max_in_flight_requests_per_connection=1,
            )
            logger.info(f"Kafka producer connected to {settings.KAFKA_BOOTSTRAP_SERVERS}")
        except KafkaError as e:
            logger.error(f"Failed to connect Kafka producer: {e}")
            raise

    def send_event(self, event: Dict[str, Any], key: Optional[str] = None, topic: Optional[str] = None):
        """
        Send an event to Kafka.

        Args:
            event: Event dictionary
            key: Optional partition key (e.g., user_id for ordering)
            topic: Optional topic override (defaults to settings.KAFKA_TOPIC_EVENTS)
        """
        topic = topic or settings.KAFKA_TOPIC_EVENTS

        try:
            future = self._producer.send(topic, value=event, key=key)
            # Block to get result (for reliability)
            record_metadata = future.get(timeout=10)
            logger.debug(f"Event sent to {record_metadata.topic}:{record_metadata.partition}:{record_metadata.offset}")
        except KafkaError as e:
            logger.error(f"Failed to send event: {e}")
            raise

    def close(self):
        """Close producer and flush pending messages."""
        if self._producer:
            self._producer.flush()
            self._producer.close()
            logger.info("Kafka producer closed")


class KafkaConsumerClient:
    """
    Kafka consumer for processing events.
    """
    def __init__(self, group_id: Optional[str] = None, topics: Optional[list] = None):
        self.group_id = group_id or settings.KAFKA_CONSUMER_GROUP
        self.topics = topics or [settings.KAFKA_TOPIC_EVENTS]
        self._consumer: Optional[KafkaConsumer] = None
        self.connect()

    def connect(self):
        """Establish Kafka consumer connection."""
        try:
            self._consumer = KafkaConsumer(
                *self.topics,
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS.split(','),
                group_id=self.group_id,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                key_deserializer=lambda k: k.decode('utf-8') if k else None,
                auto_offset_reset='earliest',  # Start from beginning if no offset
                enable_auto_commit=True,
                auto_commit_interval_ms=1000,
            )
            logger.info(f"Kafka consumer connected (group={self.group_id}, topics={self.topics})")
        except KafkaError as e:
            logger.error(f"Failed to connect Kafka consumer: {e}")
            raise

    def consume(self, handler: Callable[[Dict[str, Any]], None]):
        """
        Consume messages and pass to handler function.

        Args:
            handler: Function that processes each event
        """
        logger.info("Starting event consumption loop...")
        try:
            for message in self._consumer:
                try:
                    event = message.value
                    logger.debug(f"Received event: {event.get('event_type')} from user {event.get('user_id')}")
                    handler(event)
                except Exception as e:
                    logger.error(f"Error processing event: {e}", exc_info=True)
                    # Continue processing other messages
        except KeyboardInterrupt:
            logger.info("Consumer interrupted by user")
        finally:
            self.close()

    def close(self):
        """Close consumer connection."""
        if self._consumer:
            self._consumer.close()
            logger.info("Kafka consumer closed")
