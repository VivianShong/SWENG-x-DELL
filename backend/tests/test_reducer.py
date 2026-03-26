import pytest
import redis
import os
import time
from reducer.main import Reducer
from unittest import TestCase


def _assert_session(actual: dict, expected: dict):
    """Compare session state dicts, treating product_prices_total as a float."""
    for key, exp_val in expected.items():
        assert key in actual, f"Key '{key}' missing from session state"
        if key == "product_prices_total":
            assert pytest.approx(float(actual[key]), rel=1e-6) == float(exp_val), (
                f"product_prices_total: got {actual[key]!r}, expected ~{exp_val!r}"
            )
        else:
            assert actual[key] == exp_val, (
                f"Key '{key}': got {actual[key]!r}, expected {exp_val!r}"
            )

class TestReducer:
    @pytest.fixture
    def reducer(self):
        return Reducer()

    
    @pytest.fixture
    def redis_server(self):
        # Fetch Redis details
        host = os.getenv("REDIS_HOST", "localhost")
        password = os.getenv("REDIS_PASSWORD")
        port = int(os.getenv("REDIS_PORT_HOST", os.getenv("REDIS_PORT", "6379")))
        REDIS_SERVER = redis.Redis(host=host, password=password, port=port, decode_responses=True)

        # Test connection
        successful_connection = False
        for attempt in range(1, 6):
                try:
                    if REDIS_SERVER.ping():
                        successful_connection = True
                except Exception as e:
                    print(f"Could not connect to Redis for reason {e} - Attempt {attempt}/5")
                    time.sleep(1)
        if not successful_connection:
            raise RuntimeError("Could not connect to Redis server!")
        
        # Clean database between tests
        REDIS_SERVER.flushdb()
        yield REDIS_SERVER
        REDIS_SERVER.flushdb()
        
        # Close connection
        REDIS_SERVER.close()

    def test_adding_event(self):
        pass
    
    """Should handle different brand case variations."""
    def test_case_insensitive_brand(self, reducer, redis_server):
        events = [
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "brand": "DELL", "price": 699.99, "product_details": {"name": "Dell", "description": "test"}},
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "brand": "Dell", "price": 1299.99, "product_details": {"name": "Dell", "description": "test"}},
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "brand": "dell", "price": 1499.99, "product_details": {"name": "Dell", "description": "test"}},
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "brand": "dElL", "price": 579.99, "product_details": {"name": "Dell", "description": "test"}},
        ]

        for event in events:
            reducer.update_session(event)

        expected_session_state = {
                "session_id": '1234',
                "user_id": '5678',
                "session_start_time": "2026-02-05T13:40:00.000Z",
                "last_event_at": "2026-02-05T13:40:00.000Z",

                # Counters
                "event_count": '4',
                "click_count": '0',
                "hover_count": '0',
                "search_count": '0',

                # Category tracking
                "dell_clicks": '4',
                "gaming_clicks": '0',
                "high_value_clicks": '0',

                # Product price tracking
                "product_prices_total": '4079.95999999999999996',
                "product_count": '4'
        }
        session_state = redis_server.hgetall(1234)
        _assert_session(session_state, expected_session_state)
    
    """Should detect 'gaming' keyword case-insensitively."""
    def test_case_insensitive_gaming_keyword(self, reducer, redis_server):
        events = [
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "product_details": {"name": "test", "description": "GAMING desktop"}, "price": 2199.99, "brand": "alienware"},
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "product_details": {"name": "test", "description": "Gaming monitor"}, "price": 1199.99, "brand": "alienware"},
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "product_details": {"name": "test", "description": "gAmInG keyboard"}, "price": 99.99, "brand": "dell"},
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "product_details": {"name": "test", "description": "gaming mouse"}, "price": 79.99, "brand": "dell"},
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "product_details": {"name": "test", "description": "GaMiNg headset"}, "price": 149.99, "brand": "alienware"},
        ]
        for event in events:
            reducer.update_session(event)

        expected_session_state = {
                "session_id": '1234',
                "user_id": '5678',
                "session_start_time": "2026-02-05T13:40:00.000Z",
                "last_event_at": "2026-02-05T13:40:00.000Z",

                # Counters
                "event_count": '5',
                "click_count": '0',
                "hover_count": '0',
                "search_count": '0',

                # Category tracking
                "dell_clicks": '2',
                "gaming_clicks": '5',
                "high_value_clicks": '1',

                # Product price tracking
                "product_prices_total": '3729.94999999999999996',
                "product_count": '5'
        }
        session_state = redis_server.hgetall(1234)
        _assert_session(session_state, expected_session_state)

    """Should detect 'gaming' keyword anywhere in description."""
    def test_gaming_in_middle_of_description(self, reducer, redis_server): 
        events = [
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "product_details": {"name": "test", "description": "High-performance gaming desktop for professionals"}, "price": 2199.99, "brand": "alienware"},
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "product_details": {"name": "test", "description": "Monitor with gaming features"}, "price": 1199.99, "brand": "alienware"},
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "product_details": {"name": "test", "description": "Professional gaming equipment"}, "price": 99.99, "brand": "dell"},
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "product_details": {"name": "test", "description": "Best gaming laptop available"}, "price": 2499.99, "brand": "alienware"},
            {"user_session": 1234, "user_id": 5678, "event_type": "view", "event_time": "2026-02-05T13:40:00.000Z", "product_details": {"name": "test", "description": "Ultimate gaming experience guaranteed"}, "price": 149.99, "brand": "alienware"},
        ]
        for event in events:
            reducer.update_session(event)

        expected_session_state = {
                "session_id": '1234',
                "user_id": '5678',
                "session_start_time": "2026-02-05T13:40:00.000Z",
                "last_event_at": "2026-02-05T13:40:00.000Z",

                # Counters
                "event_count": '5',
                "click_count": '0',
                "hover_count": '0',
                "search_count": '0',

                # Category tracking
                "dell_clicks": '1',
                "gaming_clicks": '5',
                "high_value_clicks": '2',

                # Product price tracking
                "product_prices_total": '6149.95000000000000018',
                "product_count": '5'
        }
        session_state = redis_server.hgetall(1234)
        _assert_session(session_state, expected_session_state)
    