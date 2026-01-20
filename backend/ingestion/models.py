"""
Domain models for events and user context.
"""
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum


class EventType(str, Enum):
    """Supported event types."""
    PAGE_VIEW = "page_view"
    SEARCH_QUERY = "search_query"
    FILTER_APPLIED = "filter_applied"
    SORT_CHANGED = "sort_changed"
    VIEW_PRODUCT = "view_product"
    READ_REVIEWS = "read_reviews"
    ADD_TO_CART = "add_to_cart"
    REMOVE_FROM_CART = "remove_from_cart"
    CHECKOUT_START = "checkout_start"
    PURCHASE_COMPLETED = "purchase_completed"
    ERROR_VIEWED = "error_viewed"
    RAGE_CLICK = "rage_click"
    COPY_TEXT = "copy_text"


class Event(BaseModel):
    """Standard event envelope."""
    event_id: str
    user_id: str
    session_id: str
    event_type: str
    timestamp: str
    device: str
    properties: Dict[str, Any] = Field(default_factory=dict)

    def get_datetime(self) -> datetime:
        """Parse timestamp string to datetime."""
        return datetime.fromisoformat(self.timestamp.replace('Z', '+00:00'))


class UserIntent(str, Enum):
    """User intent classification."""
    HIGH_PURCHASE_INTENT = "high_purchase_intent"
    BROWSING = "browsing"
    FRUSTRATED = "frustrated"
    PRICE_COMPARING = "price_comparing"
    RESEARCHING = "researching"
    ABANDONED_CART = "abandoned_cart"
    UNKNOWN = "unknown"


class UserContext(BaseModel):
    """
    Complete user context stored in Redis.
    This is what your decision-making system uses.
    """
    user_id: str
    last_updated: str

    # Behavioral Signals
    session_count: int = 0
    total_events: int = 0
    product_views: List[str] = Field(default_factory=list)  # Product IDs viewed
    searches: List[str] = Field(default_factory=list)  # Recent search queries
    cart_items: List[str] = Field(default_factory=list)  # Current cart product IDs

    # Intent Signals
    current_intent: UserIntent = UserIntent.UNKNOWN
    rage_click_count: int = 0
    error_count: int = 0
    purchase_count: int = 0

    # Session-specific
    current_session_id: Optional[str] = None
    last_event_type: Optional[str] = None

    # Metadata
    device: Optional[str] = None
    last_product_viewed: Optional[str] = None

    # Flags for decision-making
    is_frustrated: bool = False
    has_high_intent: bool = False
    likely_to_convert: bool = False
