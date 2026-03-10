"""Integration test: verifies the full event pipeline end-to-end.

Flow tested:
    Frontend events → Ingestion (HTTP) → Kafka → Engine → Redis + PostgreSQL

Assertions:
    1. Personas are identified and stored in Redis
    2. category_interest scores in Redis are weighted (view=1, cart=5, purchase=10)
    3. raw_events rows exist in PostgreSQL
    4. user_features rows in PostgreSQL reflect weighted interest scores

Run with:
    python -m pytest tests/test_integration.py -v
Or standalone:
    python tests/test_integration.py
"""

import json
import os
import time

import psycopg2
import pytest
import redis
import requests

INGESTION_URL = os.getenv("INGEST_URL", "http://localhost:8010/events")
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT") or os.getenv("REDIS_PORT_HOST", "6379"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD") or None
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5433"))
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD") or None
POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_DB = os.getenv("POSTGRES_DB", "postgres")


def _services_available() -> bool:
    """Return True only when both the ingestion API and PostgreSQL are reachable."""
    try:
        requests.get(INGESTION_URL.replace("/events", "/health"), timeout=2)
    except Exception:
        return False
    try:
        conn = psycopg2.connect(
            dbname=POSTGRES_DB, user=POSTGRES_USER,
            password=POSTGRES_PASSWORD, host=POSTGRES_HOST, port=POSTGRES_PORT,
            connect_timeout=2,
        )
        conn.close()
    except Exception:
        return False
    return True


pytestmark = pytest.mark.skipif(
    not _services_available(),
    reason="Full Docker stack not running — start with: docker-compose up -d",
)

# Weights must match engine/db.py
EVENT_WEIGHTS = {"view": 1, "cart": 5, "purchase": 10}

# How long to wait for the engine to process a batch (poll timeout=5s + flush time)
PROCESSING_WAIT_SECS = 15


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _redis_client():
    return redis.Redis(
        host=REDIS_HOST, password=REDIS_PASSWORD, port=REDIS_PORT, decode_responses=True
    )


def _pg_conn():
    return psycopg2.connect(
        dbname=POSTGRES_DB, user=POSTGRES_USER,
        password=POSTGRES_PASSWORD, host=POSTGRES_HOST, port=POSTGRES_PORT,
    )


def _send_event(event: dict) -> bool:
    try:
        resp = requests.post(INGESTION_URL, json=event, timeout=5)
        return resp.status_code == 200
    except Exception as exc:
        print(f"  ✗ Failed to POST event: {exc}")
        return False


# ---------------------------------------------------------------------------
# Test events
# ---------------------------------------------------------------------------

def _build_events(session: str) -> list:
    """
    5 view events on gaming products >€2000   → gamer + high value customer personas
    1 cart event on electronics.laptop         → cart weight=5
    1 purchase event on electronics.laptop     → purchase weight=10
    Expected electronics.laptop interest: view(1) + cart(5) + purchase(10) = 16
    """
    base = {
        "user_id": 99999,
        "user_session": session,
        "event_time": "2026-03-04T10:00:00.000Z",
        "brand": "alienware",
    }
    return [
        {**base, "event_type": "view", "product_id": 1, "price": 2199.99,
         "category_code": "electronics.desktop",
         "product_details": {"name": "Alienware Aurora", "description": "High-performance gaming desktop"}},
        {**base, "event_type": "view", "product_id": 2, "price": 2299.99,
         "category_code": "electronics.monitor",
         "product_details": {"name": "Alienware Monitor", "description": "Ultra-wide curved gaming monitor"}},
        {**base, "event_type": "view", "product_id": 3, "price": 2399.99,
         "category_code": "electronics.workstation",
         "product_details": {"name": "Precision Workstation", "description": "Professional gaming workstation"}},
        {**base, "event_type": "view", "product_id": 4, "price": 2899.99,
         "category_code": "electronics.desktop",
         "product_details": {"name": "Alienware Gaming PC", "description": "Ultimate gaming machine"}},
        {**base, "event_type": "view", "product_id": 5, "price": 2499.99,
         "category_code": "electronics.laptop",
         "product_details": {"name": "Alienware Laptop", "description": "Premium gaming laptop"}},
        # cart + purchase on laptop to test weighted scoring
        {**base, "event_type": "cart", "product_id": 5, "price": 2499.99,
         "category_code": "electronics.laptop",
         "product_details": {"name": "Alienware Laptop", "description": "Premium gaming laptop"}},
        {**base, "event_type": "purchase", "product_id": 5, "price": 2499.99,
         "category_code": "electronics.laptop",
         "product_details": {"name": "Alienware Laptop", "description": "Premium gaming laptop"}},
    ]


# ---------------------------------------------------------------------------
# Main test function
# ---------------------------------------------------------------------------

def test_full_pipeline():
    """End-to-end pipeline: ingestion → Kafka → engine → Redis + PostgreSQL."""

    print("\n=== Testing User Context Engine Integration ===\n")
    test_session = f"integration-test-{int(time.time())}"

    # --- Redis connectivity ---
    rc = _redis_client()
    try:
        rc.ping()
        print("✓ Redis connection successful")
    except Exception as exc:
        print(f"✗ Redis connection failed: {exc}")
        assert False, "Redis unavailable"

    # --- PostgreSQL connectivity ---
    pg = None
    try:
        pg = _pg_conn()
        print("✓ PostgreSQL connection successful")
    except Exception as exc:
        print(f"✗ PostgreSQL connection failed: {exc}")
        assert False, "PostgreSQL unavailable"

    # --- Send events ---
    events = _build_events(test_session)
    print(f"\nSending {len(events)} events (session: {test_session})...")
    for i, event in enumerate(events, 1):
        ok = _send_event(event)
        assert ok, f"Event {i}/{len(events)} ({event['event_type']}) failed to send"
        print(f"  ✓ Event {i}/{len(events)} [{event['event_type']}] sent")

    # --- Wait for engine batch flush ---
    print(f"\nWaiting {PROCESSING_WAIT_SECS}s for engine batch to flush...")
    time.sleep(PROCESSING_WAIT_SECS)

    try:
        # ----------------------------------------------------------------
        # 1. Personas in Redis
        # ----------------------------------------------------------------
        personas_json = rc.hget(f"user:{test_session}", "personas")
        assert personas_json, "No personas found in Redis — check engine logs"
        personas = json.loads(personas_json)
        print(f"✓ Personas: {personas}")
        assert "gamer" in personas, f"Expected 'gamer' in {personas}"
        assert "high value customer" in personas, f"Expected 'high value customer' in {personas}"
        print("✓ Expected personas found (gamer + high value customer)")

        # ----------------------------------------------------------------
        # 2. Weighted category_interest in Redis
        # ----------------------------------------------------------------
        stats_json = rc.hget(f"user:{test_session}", "stats")
        assert stats_json, "No stats found in Redis"
        stats = json.loads(stats_json)
        interest = stats.get("category_interest", {})
        print(f"✓ Redis category_interest: {interest}")

        # electronics.laptop: view(1) + cart(5) + purchase(10) = 16
        laptop_score = interest.get("electronics.laptop", 0)
        assert laptop_score == 16, (
            f"Expected electronics.laptop interest=16, got {laptop_score}"
        )
        print(f"✓ electronics.laptop interest = {laptop_score} (1+5+10)")

        # electronics.desktop: 2× view = 2
        desktop_score = interest.get("electronics.desktop", 0)
        assert desktop_score == 2, (
            f"Expected electronics.desktop interest=2 (2 views), got {desktop_score}"
        )
        print(f"✓ electronics.desktop interest = {desktop_score} (2 views)")

        # ----------------------------------------------------------------
        # 3. raw_events in PostgreSQL
        # ----------------------------------------------------------------
        with pg.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM raw_events WHERE user_session = %s",
                (test_session,),
            )
            raw_count = cur.fetchone()[0]
        assert raw_count == len(events), (
            f"Expected {len(events)} rows in raw_events, got {raw_count}"
        )
        print(f"✓ raw_events: {raw_count} rows in PostgreSQL")

        # ----------------------------------------------------------------
        # 4. user_features weighted scores in PostgreSQL
        # ----------------------------------------------------------------
        with pg.cursor() as cur:
            cur.execute("""
                SELECT interest_electronics_laptop,
                       view_electronics_laptop,
                       cart_electronics_laptop,
                       purchase_electronics_laptop,
                       total_events
                FROM user_features
                WHERE user_session = %s
            """, (test_session,))
            feature_row = cur.fetchone()

        assert feature_row is not None, "No row in user_features for test session"
        score, views, carts, purchases, total = feature_row
        print(f"✓ user_features row: interest_laptop={score}, views={views}, carts={carts}, purchases={purchases}, total_events={total}")

        # electronics.laptop: view(1) + cart(5) + purchase(10) = 16
        assert float(score) == 16.0, f"Expected laptop score=16, got {score}"
        assert views == 1, f"Expected 1 view, got {views}"
        assert carts == 1, f"Expected 1 cart, got {carts}"
        assert purchases == 1, f"Expected 1 purchase, got {purchases}"
        assert total == len(events), f"Expected total_events={len(events)}, got {total}"
        print(f"✓ electronics.laptop: score={score}, views={views}, carts={carts}, purchases={purchases}")

        print("\n=== Integration Test PASSED ===\n")
        return True

    finally:
        # Cleanup test data
        rc.delete(f"user:{test_session}")
        rc.close()
        try:
            with pg.cursor() as cur:
                cur.execute("DELETE FROM raw_events WHERE user_session = %s", (test_session,))
                cur.execute("DELETE FROM user_features WHERE user_session = %s", (test_session,))
            pg.commit()
        except Exception:
            pass
        pg.close()


if __name__ == "__main__":
    success = test_full_pipeline()
    exit(0 if success else 1)
