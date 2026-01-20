"""
API integration tests.
"""
import pytest
from fastapi.testclient import TestClient
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.main import app

client = TestClient(app)


def test_root():
    """Test root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "User Context Engine API"
    assert "version" in data


def test_health_check():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "redis_connected" in data
    assert "kafka_connected" in data


def test_receive_event():
    """Test event ingestion endpoint."""
    event_payload = {
        "event_id": "test_evt_123",
        "user_id": "test_user_1",
        "session_id": "test_session_1",
        "event_type": "view_product",
        "timestamp": "2024-01-20T10:30:00Z",
        "device": "desktop",
        "properties": {
            "product_id": "p_101",
            "name": "Test Product",
            "price": 99.99
        }
    }

    response = client.post("/event", json=event_payload)
    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "accepted"
    assert data["event_id"] == "test_evt_123"


def test_get_user_context_not_found():
    """Test getting context for non-existent user."""
    response = client.get("/context/nonexistent_user")
    assert response.status_code == 404


def test_get_session_events_not_found():
    """Test getting events for non-existent session."""
    response = client.get("/session/nonexistent_session/events")
    assert response.status_code == 404
