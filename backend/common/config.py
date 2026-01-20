"""
Centralized configuration management using Pydantic Settings.
Reads from .env file and environment variables.
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Redis Configuration
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None

    # Kafka/Redpanda Configuration
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_TOPIC_EVENTS: str = "user-events"
    KAFKA_CONSUMER_GROUP: str = "context-engine-processors"

    # API Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_RELOAD: bool = True

    # Context Engine Configuration
    RAGE_CLICK_THRESHOLD: int = 5  # clicks per second
    CART_ABANDON_TIMEOUT: int = 300  # seconds
    HIGH_INTENT_VIEW_COUNT: int = 3  # product views in session

    # Logging
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()
