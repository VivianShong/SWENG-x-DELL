"""Pydantic schemas for event validation."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class Product(BaseModel):
    """Product information."""

    category: str
    brand: str
    price: float


class Interaction(BaseModel):
    """User interaction details."""

    type: str
    target: Optional[str] = None
    clicks_detected: Optional[int] = None


class Event(BaseModel):
    """User event schema."""

    persona: str
    event_time: datetime
    event_type: str
    user_id: int
    user_session: str
    product: Product
    interaction: Interaction
