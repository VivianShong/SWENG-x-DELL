"""
Redis client wrapper with connection pooling and helper methods.
"""
import json
from typing import Optional, Dict, Any, List
import redis
from .config import settings
from .logger import get_logger

logger = get_logger(__name__)


class RedisClient:
    """
    Singleton Redis client with helper methods for user context storage.
    """
    _instance: Optional['RedisClient'] = None
    _client: Optional[redis.Redis] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._client is None:
            self.connect()

    def connect(self):
        """Establish Redis connection with connection pooling."""
        try:
            self._client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                password=settings.REDIS_PASSWORD,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_keepalive=True,
            )
            # Test connection
            self._client.ping()
            logger.info(f"Connected to Redis at {settings.REDIS_HOST}:{settings.REDIS_PORT}")
        except redis.RedisError as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise

    @property
    def client(self) -> redis.Redis:
        """Get the underlying Redis client."""
        if self._client is None:
            self.connect()
        return self._client

    # --- User Context Methods ---

    def get_user_context(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve full user context as JSON.

        Args:
            user_id: User identifier

        Returns:
            User context dictionary or None if not found
        """
        key = f"user:{user_id}:context"
        data = self._client.get(key)
        if data:
            return json.loads(data)
        return None

    def set_user_context(self, user_id: str, context: Dict[str, Any], ttl: int = 86400):
        """
        Store user context with TTL (default 24 hours).

        Args:
            user_id: User identifier
            context: Context dictionary to store
            ttl: Time to live in seconds
        """
        key = f"user:{user_id}:context"
        self._client.setex(key, ttl, json.dumps(context))

    def update_user_field(self, user_id: str, field: str, value: Any):
        """
        Update a specific field in user context using hash operations.

        Args:
            user_id: User identifier
            field: Field name
            value: Value to set (will be JSON serialized if dict/list)
        """
        key = f"user:{user_id}:fields"
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        self._client.hset(key, field, value)

    def get_user_field(self, user_id: str, field: str) -> Optional[Any]:
        """
        Get a specific field from user context.

        Args:
            user_id: User identifier
            field: Field name

        Returns:
            Field value or None
        """
        key = f"user:{user_id}:fields"
        value = self._client.hget(key, field)
        if value:
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
        return None

    def increment_counter(self, user_id: str, counter_name: str, amount: int = 1) -> int:
        """
        Increment a counter for a user.

        Args:
            user_id: User identifier
            counter_name: Name of the counter
            amount: Amount to increment by

        Returns:
            New counter value
        """
        key = f"user:{user_id}:counter:{counter_name}"
        return self._client.incrby(key, amount)

    def get_session_events(self, session_id: str) -> List[Dict[str, Any]]:
        """
        Get all events for a session (stored as a list).

        Args:
            session_id: Session identifier

        Returns:
            List of event dictionaries
        """
        key = f"session:{session_id}:events"
        events = self._client.lrange(key, 0, -1)
        return [json.loads(event) for event in events]

    def add_session_event(self, session_id: str, event: Dict[str, Any], ttl: int = 3600):
        """
        Add an event to a session's event list.

        Args:
            session_id: Session identifier
            event: Event dictionary
            ttl: Time to live in seconds (default 1 hour)
        """
        key = f"session:{session_id}:events"
        self._client.rpush(key, json.dumps(event))
        self._client.expire(key, ttl)

    def close(self):
        """Close Redis connection."""
        if self._client:
            self._client.close()
            logger.info("Redis connection closed")
