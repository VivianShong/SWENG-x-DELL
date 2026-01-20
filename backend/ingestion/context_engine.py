"""
Context Engine - Core logic for analyzing events and making decisions.
"""
from typing import Optional
from datetime import datetime, timedelta
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common import get_logger, settings
from models import Event, UserContext, UserIntent, EventType

logger = get_logger(__name__)


class ContextEngine:
    """
    Analyzes events and updates user context with intelligent decisions.
    """

    def __init__(self):
        self.rage_click_threshold = settings.RAGE_CLICK_THRESHOLD
        self.high_intent_view_count = settings.HIGH_INTENT_VIEW_COUNT

    def process_event(self, event: Event, current_context: Optional[UserContext]) -> UserContext:
        """
        Process a single event and update user context.

        Args:
            event: Incoming event
            current_context: Existing user context or None

        Returns:
            Updated user context
        """
        # Initialize context if new user
        if current_context is None:
            current_context = UserContext(
                user_id=event.user_id,
                last_updated=event.timestamp,
            )
            logger.info(f"New user context created for {event.user_id}")

        # Update basic metadata
        current_context.total_events += 1
        current_context.last_updated = event.timestamp
        current_context.last_event_type = event.event_type
        current_context.device = event.device

        # Track session
        if current_context.current_session_id != event.session_id:
            current_context.session_count += 1
            current_context.current_session_id = event.session_id

        # Process event by type
        self._process_by_type(event, current_context)

        # Analyze and classify intent
        self._classify_intent(current_context)

        # Set decision flags
        self._set_decision_flags(current_context)

        logger.debug(f"Context updated for {event.user_id}: intent={current_context.current_intent}")

        return current_context

    def _process_by_type(self, event: Event, context: UserContext):
        """Process event based on its type."""
        event_type = event.event_type

        if event_type == EventType.VIEW_PRODUCT:
            product_id = event.properties.get("product_id")
            if product_id:
                context.product_views.append(product_id)
                context.last_product_viewed = product_id
                # Keep only last 10 views
                context.product_views = context.product_views[-10:]

        elif event_type == EventType.SEARCH_QUERY:
            query = event.properties.get("query")
            if query:
                context.searches.append(query)
                context.searches = context.searches[-5:]  # Keep last 5 searches

        elif event_type == EventType.ADD_TO_CART:
            product_id = event.properties.get("product_id")
            if product_id and product_id not in context.cart_items:
                context.cart_items.append(product_id)

        elif event_type == EventType.REMOVE_FROM_CART:
            product_id = event.properties.get("product_id")
            if product_id and product_id in context.cart_items:
                context.cart_items.remove(product_id)

        elif event_type == EventType.PURCHASE_COMPLETED:
            context.purchase_count += 1
            context.cart_items = []  # Clear cart

        elif event_type == EventType.RAGE_CLICK:
            context.rage_click_count += 1
            clicks_per_second = event.properties.get("clicks_per_second", 0)
            if clicks_per_second >= self.rage_click_threshold:
                logger.warning(f"RAGE CLICK detected for user {context.user_id}: {clicks_per_second} clicks/sec")

        elif event_type == EventType.ERROR_VIEWED:
            context.error_count += 1
            error_msg = event.properties.get("error_message", "Unknown")
            logger.warning(f"User {context.user_id} encountered error: {error_msg}")

        elif event_type == EventType.COPY_TEXT:
            # Signal of price comparison behavior
            pass

    def _classify_intent(self, context: UserContext):
        """
        Classify user intent based on behavioral signals.
        """
        # Frustrated user detection
        if context.rage_click_count > 0 or context.error_count >= 2:
            context.current_intent = UserIntent.FRUSTRATED
            return

        # High purchase intent
        if len(context.product_views) >= self.high_intent_view_count and len(context.cart_items) > 0:
            context.current_intent = UserIntent.HIGH_PURCHASE_INTENT
            return

        # Cart abandonment
        if len(context.cart_items) > 0 and context.last_event_type not in [
            EventType.ADD_TO_CART, EventType.CHECKOUT_START, EventType.PURCHASE_COMPLETED
        ]:
            context.current_intent = UserIntent.ABANDONED_CART
            return

        # Price comparing
        if context.last_event_type == EventType.COPY_TEXT or len(context.searches) >= 3:
            context.current_intent = UserIntent.PRICE_COMPARING
            return

        # Researching
        if context.last_event_type == EventType.READ_REVIEWS:
            context.current_intent = UserIntent.RESEARCHING
            return

        # Browsing
        if len(context.product_views) > 0:
            context.current_intent = UserIntent.BROWSING
            return

        # Default
        context.current_intent = UserIntent.UNKNOWN

    def _set_decision_flags(self, context: UserContext):
        """
        Set actionable flags for decision-making systems.
        These flags can trigger interventions (popups, discounts, support chat, etc.)
        """
        # Frustrated user flag
        context.is_frustrated = context.current_intent == UserIntent.FRUSTRATED

        # High intent flag
        context.has_high_intent = context.current_intent == UserIntent.HIGH_PURCHASE_INTENT

        # Likely to convert (has items in cart + viewed multiple products)
        context.likely_to_convert = (
            len(context.cart_items) > 0 and
            len(context.product_views) >= 2 and
            not context.is_frustrated
        )

        # Log important flags
        if context.is_frustrated:
            logger.warning(f"User {context.user_id} is FRUSTRATED - consider intervention")
        if context.has_high_intent:
            logger.info(f"User {context.user_id} has HIGH PURCHASE INTENT")
        if context.likely_to_convert:
            logger.info(f"User {context.user_id} is LIKELY TO CONVERT")
