"""
FastAPI dependency injection for shared resources.
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from functools import lru_cache
from common import RedisClient, KafkaProducerClient, get_logger

logger = get_logger(__name__)


@lru_cache()
def get_redis_client() -> RedisClient:
    """
    Get singleton Redis client instance.
    """
    return RedisClient()


@lru_cache()
def get_kafka_producer() -> KafkaProducerClient:
    """
    Get singleton Kafka producer instance.
    """
    return KafkaProducerClient()
