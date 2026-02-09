"""Tests for the rules engine persona identification."""

import pytest
from engine.rules_engine import (
    RulesEngine,
    DellLoyalCustomerRule,
    HighValueCustomerRule,
    GamerRule,
)
import redis
import os
import time

class TestDellLoyalCustomerRule:
    """Tests for Dell Loyal Customer Rule: 80% of clicks on Dell products."""

    def test_exactly_80_percent_dell_clicks(self):
        """Should identify user as Dell loyal with exactly 80% Dell clicks."""
        rule = DellLoyalCustomerRule()
        events = [
            {
                "event_time": "2026-02-05T13:36:47.736Z",
                "event_type": "view",
                "product_id": 1,
                "category_code": "electronics.laptop",
                "product_details": {
                    "name": "Inspiron 15 Laptop",
                    "description": "Dell laptop"
                },
                "brand": "dell",
                "price": 699.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            },
            {
                "event_time": "2026-02-05T13:37:00.000Z",
                "event_type": "view",
                "product_id": 2,
                "category_code": "electronics.laptop",
                "product_details": {
                    "name": "XPS 13 Plus",
                    "description": "Dell laptop"
                },
                "brand": "dell",
                "price": 1299.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            },
            {
                "event_time": "2026-02-05T13:38:00.000Z",
                "event_type": "view",
                "product_id": 4,
                "category_code": "electronics.laptop",
                "product_details": {
                    "name": "Latitude 7440",
                    "description": "Dell laptop"
                },
                "brand": "dell",
                "price": 1499.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            },
            {
                "event_time": "2026-02-05T13:39:00.000Z",
                "event_type": "view",
                "product_id": 5,
                "category_code": "electronics.laptop",
                "product_details": {
                    "name": "UltraSharp 27",
                    "description": "Dell monitor"
                },
                "brand": "dell",
                "price": 579.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            },
            {
                "event_time": "2026-02-05T13:40:00.000Z",
                "event_type": "view",
                "product_id": 3,
                "category_code": "electronics.desktop",
                "product_details": {
                    "name": "Alienware Aurora",
                    "description": "Gaming desktop"
                },
                "brand": "alienware",
                "price": 2199.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            }
        ]

        assert rule.evaluate(events) is True

    def test_above_80_percent_dell_clicks(self):
        """Should identify user as Dell loyal with >80% Dell clicks."""
        rule = DellLoyalCustomerRule()
        events = [
            {"brand": "dell", "price": 699.99, "product_details": {"name": "Dell", "description": "test"}},
            {"brand": "dell", "price": 1299.99, "product_details": {"name": "Dell", "description": "test"}},
            {"brand": "dell", "price": 1499.99, "product_details": {"name": "Dell", "description": "test"}},
            {"brand": "dell", "price": 579.99, "product_details": {"name": "Dell", "description": "test"}},
            {"brand": "dell", "price": 2899.99, "product_details": {"name": "Dell", "description": "test"}},
            {"brand": "alienware", "price": 2199.99, "product_details": {"name": "Alienware", "description": "test"}},
        ]

        assert rule.evaluate(events) is True

    def test_below_80_percent_dell_clicks(self):
        """Should NOT identify user as Dell loyal with <80% Dell clicks."""
        rule = DellLoyalCustomerRule()
        events = [
            {"brand": "dell", "price": 699.99, "product_details": {"name": "Dell", "description": "test"}},
            {"brand": "dell", "price": 1299.99, "product_details": {"name": "Dell", "description": "test"}},
            {"brand": "dell", "price": 1499.99, "product_details": {"name": "Dell", "description": "test"}},
            {"brand": "alienware", "price": 2199.99, "product_details": {"name": "Alienware", "description": "test"}},
            {"brand": "alienware", "price": 1199.99, "product_details": {"name": "Alienware", "description": "test"}},
        ]

        assert rule.evaluate(events) is False

    def test_empty_events(self):
        """Should return False for empty events list."""
        rule = DellLoyalCustomerRule()
        events = []

        assert rule.evaluate(events) is False

    def test_case_insensitive_brand(self):
        """Should handle different brand case variations."""
        rule = DellLoyalCustomerRule()
        events = [
            {"brand": "DELL", "price": 699.99, "product_details": {"name": "Dell", "description": "test"}},
            {"brand": "Dell", "price": 1299.99, "product_details": {"name": "Dell", "description": "test"}},
            {"brand": "dell", "price": 1499.99, "product_details": {"name": "Dell", "description": "test"}},
            {"brand": "dElL", "price": 579.99, "product_details": {"name": "Dell", "description": "test"}},
        ]

        assert rule.evaluate(events) is True


class TestHighValueCustomerRule:
    """Tests for High Value Customer Rule: >=5 clicks on items >2000 euros."""

    def test_exactly_5_high_value_clicks(self):
        """Should identify user as high value with exactly 5 clicks >2000 euros."""
        rule = HighValueCustomerRule()
        events = [
            {
                "event_time": "2026-02-05T13:36:47.736Z",
                "event_type": "view",
                "product_id": 3,
                "category_code": "electronics.desktop",
                "product_details": {
                    "name": "Alienware Aurora R16 Desktop",
                    "description": "High-performance gaming desktop"
                },
                "brand": "alienware",
                "price": 2199.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            },
            {
                "event_time": "2026-02-05T13:37:00.000Z",
                "event_type": "view",
                "product_id": 6,
                "category_code": "electronics.workstation",
                "product_details": {
                    "name": "Precision 5860 Tower Workstation",
                    "description": "Powerful workstation"
                },
                "brand": "dell",
                "price": 2899.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            },
            {
                "event_time": "2026-02-05T13:38:00.000Z",
                "event_type": "view",
                "product_id": 3,
                "category_code": "electronics.desktop",
                "product_details": {
                    "name": "Alienware Aurora R16 Desktop",
                    "description": "High-performance gaming desktop"
                },
                "brand": "alienware",
                "price": 2199.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            },
            {
                "event_time": "2026-02-05T13:39:00.000Z",
                "event_type": "view",
                "product_id": 6,
                "category_code": "electronics.workstation",
                "product_details": {
                    "name": "Precision 5860 Tower Workstation",
                    "description": "Powerful workstation"
                },
                "brand": "dell",
                "price": 2899.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            },
            {
                "event_time": "2026-02-05T13:40:00.000Z",
                "event_type": "view",
                "product_id": 3,
                "category_code": "electronics.desktop",
                "product_details": {
                    "name": "Alienware Aurora R16 Desktop",
                    "description": "High-performance gaming desktop"
                },
                "brand": "alienware",
                "price": 2199.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            }
        ]

        assert rule.evaluate(events) is True

    def test_more_than_5_high_value_clicks(self):
        """Should identify user as high value with >5 clicks >2000 euros."""
        rule = HighValueCustomerRule()
        events = [
            {"price": 2199.99, "brand": "alienware", "product_details": {"name": "test", "description": "test"}},
            {"price": 2899.99, "brand": "dell", "product_details": {"name": "test", "description": "test"}},
            {"price": 2199.99, "brand": "alienware", "product_details": {"name": "test", "description": "test"}},
            {"price": 2899.99, "brand": "dell", "product_details": {"name": "test", "description": "test"}},
            {"price": 2199.99, "brand": "alienware", "product_details": {"name": "test", "description": "test"}},
            {"price": 2899.99, "brand": "dell", "product_details": {"name": "test", "description": "test"}},
            {"price": 699.99, "brand": "dell", "product_details": {"name": "test", "description": "test"}},
        ]

        assert rule.evaluate(events) is True

    def test_less_than_5_high_value_clicks(self):
        """Should NOT identify user as high value with <5 clicks >2000 euros."""
        rule = HighValueCustomerRule()
        events = [
            {"price": 2199.99, "brand": "alienware", "product_details": {"name": "test", "description": "test"}},
            {"price": 2899.99, "brand": "dell", "product_details": {"name": "test", "description": "test"}},
            {"price": 699.99, "brand": "dell", "product_details": {"name": "test", "description": "test"}},
            {"price": 1299.99, "brand": "dell", "product_details": {"name": "test", "description": "test"}},
        ]

        assert rule.evaluate(events) is False

    def test_boundary_exactly_2000_euros(self):
        """Should NOT count items at exactly 2000 euros (rule is >2000)."""
        rule = HighValueCustomerRule()
        events = [
            {"price": 2000.00, "brand": "dell", "product_details": {"name": "test", "description": "test"}},
            {"price": 2000.00, "brand": "dell", "product_details": {"name": "test", "description": "test"}},
            {"price": 2000.00, "brand": "dell", "product_details": {"name": "test", "description": "test"}},
            {"price": 2000.00, "brand": "dell", "product_details": {"name": "test", "description": "test"}},
            {"price": 2000.00, "brand": "dell", "product_details": {"name": "test", "description": "test"}},
        ]

        assert rule.evaluate(events) is False

    def test_empty_events(self):
        """Should return False for empty events list."""
        rule = HighValueCustomerRule()
        events = []

        assert rule.evaluate(events) is False


class TestGamerRule:
    """Tests for Gamer Rule: >=5 clicks on items with 'gaming' in description."""

    def test_exactly_5_gaming_clicks(self):
        """Should identify user as gamer with exactly 5 gaming clicks."""
        rule = GamerRule()
        events = [
            {
                "event_time": "2026-02-05T13:36:47.736Z",
                "event_type": "view",
                "product_id": 3,
                "category_code": "electronics.desktop",
                "product_details": {
                    "name": "Alienware Aurora R16 Desktop",
                    "description": "High-performance gaming desktop built for immersive gameplay"
                },
                "brand": "alienware",
                "price": 2199.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            },
            {
                "event_time": "2026-02-05T13:37:00.000Z",
                "event_type": "view",
                "product_id": 3,
                "category_code": "electronics.desktop",
                "product_details": {
                    "name": "Alienware Aurora R16 Desktop",
                    "description": "High-performance gaming desktop built for immersive gameplay"
                },
                "brand": "alienware",
                "price": 2199.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            },
            {
                "event_time": "2026-02-05T13:38:00.000Z",
                "event_type": "view",
                "product_id": 9,
                "category_code": "electronics.monitor",
                "product_details": {
                    "name": "Alienware 34 Curved Monitor",
                    "description": "Ultra-wide curved gaming monitor with QD-OLED technology"
                },
                "brand": "alienware",
                "price": 1199.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            },
            {
                "event_time": "2026-02-05T13:39:00.000Z",
                "event_type": "view",
                "product_id": 3,
                "category_code": "electronics.desktop",
                "product_details": {
                    "name": "Alienware Aurora R16 Desktop",
                    "description": "High-performance gaming desktop built for immersive gameplay"
                },
                "brand": "alienware",
                "price": 2199.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            },
            {
                "event_time": "2026-02-05T13:40:00.000Z",
                "event_type": "view",
                "product_id": 9,
                "category_code": "electronics.monitor",
                "product_details": {
                    "name": "Alienware 34 Curved Monitor",
                    "description": "Ultra-wide curved gaming monitor with QD-OLED technology"
                },
                "brand": "alienware",
                "price": 1199.99,
                "user_id": 637798632,
                "user_session": "rwzpzcgkxms"
            }
        ]

        assert rule.evaluate(events) is True

    def test_more_than_5_gaming_clicks(self):
        """Should identify user as gamer with >5 gaming clicks."""
        rule = GamerRule()
        events = [
            {"product_details": {"name": "test", "description": "gaming desktop"}, "price": 2199.99, "brand": "alienware"},
            {"product_details": {"name": "test", "description": "gaming monitor"}, "price": 1199.99, "brand": "alienware"},
            {"product_details": {"name": "test", "description": "gaming keyboard"}, "price": 99.99, "brand": "dell"},
            {"product_details": {"name": "test", "description": "gaming mouse"}, "price": 79.99, "brand": "dell"},
            {"product_details": {"name": "test", "description": "gaming headset"}, "price": 149.99, "brand": "alienware"},
            {"product_details": {"name": "test", "description": "gaming laptop"}, "price": 2499.99, "brand": "alienware"},
            {"product_details": {"name": "test", "description": "business laptop"}, "price": 1499.99, "brand": "dell"},
        ]

        assert rule.evaluate(events) is True

    def test_less_than_5_gaming_clicks(self):
        """Should NOT identify user as gamer with <5 gaming clicks."""
        rule = GamerRule()
        events = [
            {"product_details": {"name": "test", "description": "gaming desktop"}, "price": 2199.99, "brand": "alienware"},
            {"product_details": {"name": "test", "description": "gaming monitor"}, "price": 1199.99, "brand": "alienware"},
            {"product_details": {"name": "test", "description": "business laptop"}, "price": 1499.99, "brand": "dell"},
            {"product_details": {"name": "test", "description": "workstation"}, "price": 2899.99, "brand": "dell"},
        ]

        assert rule.evaluate(events) is False

    def test_case_insensitive_gaming_keyword(self):
        """Should detect 'gaming' keyword case-insensitively."""
        rule = GamerRule()
        events = [
            {"product_details": {"name": "test", "description": "GAMING desktop"}, "price": 2199.99, "brand": "alienware"},
            {"product_details": {"name": "test", "description": "Gaming monitor"}, "price": 1199.99, "brand": "alienware"},
            {"product_details": {"name": "test", "description": "gAmInG keyboard"}, "price": 99.99, "brand": "dell"},
            {"product_details": {"name": "test", "description": "gaming mouse"}, "price": 79.99, "brand": "dell"},
            {"product_details": {"name": "test", "description": "GaMiNg headset"}, "price": 149.99, "brand": "alienware"},
        ]

        assert rule.evaluate(events) is True

    def test_gaming_in_middle_of_description(self):
        """Should detect 'gaming' keyword anywhere in description."""
        rule = GamerRule()
        events = [
            {"product_details": {"name": "test", "description": "High-performance gaming desktop for professionals"}, "price": 2199.99, "brand": "alienware"},
            {"product_details": {"name": "test", "description": "Monitor with gaming features"}, "price": 1199.99, "brand": "alienware"},
            {"product_details": {"name": "test", "description": "Professional gaming equipment"}, "price": 99.99, "brand": "dell"},
            {"product_details": {"name": "test", "description": "Best gaming laptop available"}, "price": 2499.99, "brand": "alienware"},
            {"product_details": {"name": "test", "description": "Ultimate gaming experience guaranteed"}, "price": 149.99, "brand": "alienware"},
        ]

        assert rule.evaluate(events) is True

    def test_empty_events(self):
        """Should return False for empty events list."""
        rule = GamerRule()
        events = []

        assert rule.evaluate(events) is False


class TestRulesEngine:
    """Integration tests for the RulesEngine."""

    def test_add_event(self):
        """Should add events to user session."""
        engine = RulesEngine()
        event = {
            "event_time": "2026-02-05T13:36:47.736Z",
            "event_type": "view",
            "product_id": 1,
            "category_code": "electronics.laptop",
            "product_details": {
                "name": "Inspiron 15 Laptop",
                "description": "Dell laptop"
            },
            "brand": "dell",
            "price": 699.99,
            "user_id": 637798632,
            "user_session": "rwzpzcgkxms"
        }

        engine.add_event(event)

        events = engine.get_user_events("rwzpzcgkxms")
        assert len(events) == 1
        assert events[0]["product_id"] == 1

    def test_multiple_events_same_session(self):
        """Should track multiple events for same session."""
        engine = RulesEngine()
        events = [
            {"user_session": "session1", "product_id": 1, "brand": "dell", "price": 699.99, "product_details": {"name": "test", "description": "test"}},
            {"user_session": "session1", "product_id": 2, "brand": "dell", "price": 1299.99, "product_details": {"name": "test", "description": "test"}},
            {"user_session": "session1", "product_id": 3, "brand": "alienware", "price": 2199.99, "product_details": {"name": "test", "description": "gaming"}},
        ]

        for event in events:
            engine.add_event(event)

        user_events = engine.get_user_events("session1")
        assert len(user_events) == 3

    def test_identify_dell_loyal_customer(self):
        """Should identify Dell loyal customer persona."""
        engine = RulesEngine()
        events = [
            {"user_session": "session1", "brand": "dell", "price": 699.99, "product_details": {"name": "test", "description": "test"}},
            {"user_session": "session1", "brand": "dell", "price": 1299.99, "product_details": {"name": "test", "description": "test"}},
            {"user_session": "session1", "brand": "dell", "price": 1499.99, "product_details": {"name": "test", "description": "test"}},
            {"user_session": "session1", "brand": "dell", "price": 579.99, "product_details": {"name": "test", "description": "test"}},
        ]

        for event in events:
            engine.add_event(event)

        personas = engine.identify_personas("session1")
        assert "dell loyal customer" in personas

    def test_identify_high_value_customer(self):
        """Should identify high value customer persona."""
        engine = RulesEngine()
        events = [
            {"user_session": "session2", "brand": "alienware", "price": 2199.99, "product_details": {"name": "test", "description": "test"}},
            {"user_session": "session2", "brand": "dell", "price": 2899.99, "product_details": {"name": "test", "description": "test"}},
            {"user_session": "session2", "brand": "alienware", "price": 2199.99, "product_details": {"name": "test", "description": "test"}},
            {"user_session": "session2", "brand": "dell", "price": 2899.99, "product_details": {"name": "test", "description": "test"}},
            {"user_session": "session2", "brand": "alienware", "price": 2199.99, "product_details": {"name": "test", "description": "test"}},
        ]

        for event in events:
            engine.add_event(event)

        personas = engine.identify_personas("session2")
        assert "high value customer" in personas

    def test_identify_gamer(self):
        """Should identify gamer persona."""
        engine = RulesEngine()
        events = [
            {"user_session": "session3", "brand": "alienware", "price": 2199.99, "product_details": {"name": "test", "description": "gaming desktop"}},
            {"user_session": "session3", "brand": "alienware", "price": 1199.99, "product_details": {"name": "test", "description": "gaming monitor"}},
            {"user_session": "session3", "brand": "dell", "price": 99.99, "product_details": {"name": "test", "description": "gaming keyboard"}},
            {"user_session": "session3", "brand": "alienware", "price": 2199.99, "product_details": {"name": "test", "description": "gaming desktop"}},
            {"user_session": "session3", "brand": "alienware", "price": 1199.99, "product_details": {"name": "test", "description": "gaming monitor"}},
        ]

        for event in events:
            engine.add_event(event)

        personas = engine.identify_personas("session3")
        assert "gamer" in personas

    def test_identify_multiple_personas(self):
        """Should identify multiple personas when user matches multiple rules."""
        engine = RulesEngine()
        # User is both gamer and high value customer
        events = [
            {"user_session": "session4", "brand": "alienware", "price": 2199.99, "product_details": {"name": "test", "description": "gaming desktop"}},
            {"user_session": "session4", "brand": "alienware", "price": 2899.99, "product_details": {"name": "test", "description": "gaming workstation"}},
            {"user_session": "session4", "brand": "alienware", "price": 2199.99, "product_details": {"name": "test", "description": "gaming laptop"}},
            {"user_session": "session4", "brand": "alienware", "price": 2899.99, "product_details": {"name": "test", "description": "gaming server"}},
            {"user_session": "session4", "brand": "alienware", "price": 2199.99, "product_details": {"name": "test", "description": "gaming monitor"}},
        ]

        for event in events:
            engine.add_event(event)

        personas = engine.identify_personas("session4")
        assert "gamer" in personas
        assert "high value customer" in personas

    def test_get_user_summary(self):
        """Should return comprehensive user summary."""
        engine = RulesEngine()
        events = [
            {"user_session": "session5", "user_id": 123456, "brand": "dell", "price": 699.99, "category_code": "electronics.laptop", "product_details": {"name": "test", "description": "test"}},
            {"user_session": "session5", "user_id": 123456, "brand": "dell", "price": 1299.99, "category_code": "electronics.laptop", "product_details": {"name": "test", "description": "test"}},
            {"user_session": "session5", "user_id": 123456, "brand": "alienware", "price": 2199.99, "category_code": "electronics.desktop", "product_details": {"name": "test", "description": "gaming"}},
        ]

        for event in events:
            engine.add_event(event)

        summary = engine.get_user_summary("session5")

        assert summary["user_session"] == "session5"
        assert summary["user_id"] == 123456
        assert summary["total_events"] == 3
        assert "statistics" in summary
        assert "brand_distribution" in summary["statistics"]
        assert summary["statistics"]["brand_distribution"]["dell"] == 2
        assert summary["statistics"]["brand_distribution"]["alienware"] == 1
        assert summary["statistics"]["high_value_products_viewed"] == 1
        assert summary["statistics"]["total_product_value_viewed"] == pytest.approx(4199.97, rel=0.01)

    def test_separate_sessions(self):
        """Should keep events separate for different sessions."""
        engine = RulesEngine()

        # Session 1
        engine.add_event({"user_session": "session1", "brand": "dell", "price": 699.99, "product_details": {"name": "test", "description": "test"}})
        engine.add_event({"user_session": "session1", "brand": "dell", "price": 1299.99, "product_details": {"name": "test", "description": "test"}})

        # Session 2
        engine.add_event({"user_session": "session2", "brand": "alienware", "price": 2199.99, "product_details": {"name": "test", "description": "gaming"}})

        events1 = engine.get_user_events("session1")
        events2 = engine.get_user_events("session2")

        assert len(events1) == 2
        assert len(events2) == 1
        assert all(e["brand"] == "dell" for e in events1)
        assert events2[0]["brand"] == "alienware"

    def test_no_personas_identified(self):
        """Should return empty set when no rules match."""
        engine = RulesEngine()
        events = [
            {"user_session": "session6", "brand": "alienware", "price": 1199.99, "product_details": {"name": "test", "description": "monitor"}},
            {"user_session": "session6", "brand": "dell", "price": 699.99, "product_details": {"name": "test", "description": "laptop"}},
        ]

        for event in events:
            engine.add_event(event)

        personas = engine.identify_personas("session6")
        assert len(personas) == 0

    def test_database_functionality(self):
        """Should identify multiple personas when user matches multiple rules."""
        engine = RulesEngine()
        # User is both gamer and high value customer
        events = [
            {"user_session": "session7", "brand": "alienware", "price": 2199.99, "product_details": {"name": "test", "description": "gaming desktop"}},
            {"user_session": "session7", "brand": "alienware", "price": 2899.99, "product_details": {"name": "test", "description": "gaming workstation"}},
            {"user_session": "session7", "brand": "alienware", "price": 2199.99, "product_details": {"name": "test", "description": "gaming laptop"}},
            {"user_session": "session7", "brand": "alienware", "price": 2899.99, "product_details": {"name": "test", "description": "gaming server"}},
            {"user_session": "session7", "brand": "alienware", "price": 2199.99, "product_details": {"name": "test", "description": "gaming monitor"}},
        ]

        for event in events:
            engine.add_event(event)

        personas = engine.identify_personas("session7")
        assert "gamer" in personas
        assert "high value customer" in personas

        host = os.getenv("REDIS_HOST", "localhost")
        password = os.getenv("REDIS_PASSWORD")
        redis_server = redis.Redis(host=host, password=password, port="6379", decode_responses=True)
        successful_connection = False
        for attempt in range(1, 6):
                try:
                    if redis_server.ping():
                        successful_connection = True
                        break
                except Exception as e:
                    print(f"Could not connect to Redis for reason {e} - Attempt {attempt}/5")
                    time.sleep(1)
        assert successful_connection

        print(str(personas))
        # Test insertion into database
        redis_server.hset("testUser", mapping={"personas": str(personas)})
        # Test fetching existent key from database
        assert redis_server.hget("testUser", "personas") == str(personas)
        # Test delete non-existent key from database
        assert redis_server.hdel("non-existent-user", "personas") == 0
        # Test deletion of existent key from database
        assert redis_server.hdel("testUser", "personas") == 1
        # Test fetching non-existent key
        assert redis_server.hget("testUser", "personas") == None
        redis_server.close()