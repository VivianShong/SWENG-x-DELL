"""
Business logic for API operations.
"""
from typing import Optional
from common import RedisClient, get_logger
from .schemas import UserContextResponse

logger = get_logger(__name__)


class ContextService:
    """
    Service layer for user context operations.
    """

    def __init__(self, redis_client: RedisClient):
        self.redis_client = redis_client

    def get_user_context(self, user_id: str) -> Optional[UserContextResponse]:
        """
        Retrieve user context from Redis.

        Args:
            user_id: User identifier

        Returns:
            UserContextResponse or None if not found
        """
        context_data = self.redis_client.get_user_context(user_id)

        if not context_data:
            logger.info(f"No context found for user {user_id}")
            return None

        return UserContextResponse(**context_data)

    def get_session_events(self, session_id: str) -> list:
        """
        Get all events for a specific session.

        Args:
            session_id: Session identifier

        Returns:
            List of events
        """
        events = self.redis_client.get_session_events(session_id)
        logger.info(f"Retrieved {len(events)} events for session {session_id}")
        return events
