"""
Event processor - Orchestrates event processing and context updates.
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, Any
from common import RedisClient, get_logger
from models import Event, UserContext
from context_engine import ContextEngine

logger = get_logger(__name__)


class EventProcessor:
    """
    Processes events from Kafka and updates Redis with user context.
    """

    def __init__(self):
        self.redis_client = RedisClient()
        self.context_engine = ContextEngine()
        logger.info("EventProcessor initialized")

    def process(self, event_data: Dict[str, Any]):
        """
        Process a single event.

        Args:
            event_data: Raw event dictionary from Kafka
        """
        try:
            # Parse event
            event = Event(**event_data)
            logger.info(f"Processing {event.event_type} for user {event.user_id}")

            # Store event in session history
            self.redis_client.add_session_event(event.session_id, event_data)

            # Get current user context
            context_data = self.redis_client.get_user_context(event.user_id)
            current_context = UserContext(**context_data) if context_data else None

            # Process event and update context
            updated_context = self.context_engine.process_event(event, current_context)

            # Save updated context to Redis
            self.redis_client.set_user_context(
                event.user_id,
                updated_context.model_dump(),
                ttl=86400  # 24 hours
            )

            logger.debug(f"Context saved for user {event.user_id}")

        except Exception as e:
            logger.error(f"Failed to process event: {e}", exc_info=True)
            raise
