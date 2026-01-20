"""
Pydantic schemas for API request/response validation.
"""
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime


class EventRequest(BaseModel):
    """
    Incoming event from client/browser.
    """
    event_id: str
    user_id: str
    session_id: str
    event_type: str
    timestamp: str
    device: str
    properties: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_schema_extra = {
            "example": {
                "event_id": "evt_12345",
                "user_id": "u_5678",
                "session_id": "sess_abc123",
                "event_type": "view_product",
                "timestamp": "2024-01-20T10:30:00Z",
                "device": "mobile",
                "properties": {
                    "product_id": "p_101",
                    "name": "Nike Air Zoom",
                    "price": 120.00
                }
            }
        }


class EventResponse(BaseModel):
    """
    Response after receiving an event.
    """
    status: str = "accepted"
    event_id: str
    message: str = "Event queued for processing"


class UserContextResponse(BaseModel):
    """
    User context returned to clients.
    """
    user_id: str
    last_updated: str
    session_count: int
    total_events: int
    product_views: List[str]
    searches: List[str]
    cart_items: List[str]
    current_intent: str
    rage_click_count: int
    error_count: int
    purchase_count: int
    current_session_id: Optional[str]
    last_event_type: Optional[str]
    device: Optional[str]
    last_product_viewed: Optional[str]
    is_frustrated: bool
    has_high_intent: bool
    likely_to_convert: bool


class HealthResponse(BaseModel):
    """
    Health check response.
    """
    status: str
    service: str
    timestamp: str
    redis_connected: bool
    kafka_connected: bool
