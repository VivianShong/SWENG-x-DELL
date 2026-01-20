"""
Common utilities shared across API and Ingestion services.
"""
from .config import settings
from .logger import get_logger
from .redis_client import RedisClient
from .kafka_client import KafkaProducerClient, KafkaConsumerClient

__all__ = [
    "settings",
    "get_logger",
    "RedisClient",
    "KafkaProducerClient",
    "KafkaConsumerClient",
]
