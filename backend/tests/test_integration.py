"""Integration test to verify the complete event pipeline.

Run with: python -m pytest tests/test_integration.py -v
Or standalone: python tests/test_integration.py
"""

import requests
import time
import redis
import os
import json

def test_full_pipeline():
    """Test that events flow from ingestion → Kafka → engine → Redis."""

    print("\n=== Testing User Context Engine Integration ===\n")

    # Connect to Redis
    redis_client = redis.Redis(
        host="localhost",
        password=os.getenv("REDIS_PASSWORD") or None,
        port=6379,
        decode_responses=True
    )

    # Test Redis connection
    try:
        redis_client.ping()
        print("✓ Redis connection successful")
    except Exception as e:
        print(f"✗ Redis connection failed: {e}")
        print("  Make sure Redis is running: docker-compose up redis")
        return False

    # Test session ID
    test_session = f"integration-test-{int(time.time())}"

    # Send events to create "Gamer" + "High Value Customer" personas
    # Need 5+ gaming products (for gamer) AND 5+ items >€2000 (for high value)
    gaming_events = [
        {
            "event_type": "view",
            "user_id": 99999,
            "user_session": test_session,
            "event_time": "2026-02-16T10:00:00.000Z",
            "product_id": 1,
            "brand": "alienware",
            "price": 2199.99,  # >2000 ✓
            "category_code": "electronics.desktop",
            "product_details": {
                "name": "Alienware Aurora",
                "description": "High-performance gaming desktop"
            }
        },
        {
            "event_type": "view",
            "user_id": 99999,
            "user_session": test_session,
            "event_time": "2026-02-16T10:01:00.000Z",
            "product_id": 2,
            "brand": "alienware",
            "price": 2299.99,  # >2000 ✓
            "category_code": "electronics.monitor",
            "product_details": {
                "name": "Alienware Monitor",
                "description": "Ultra-wide curved gaming monitor"
            }
        },
        {
            "event_type": "view",
            "user_id": 99999,
            "user_session": test_session,
            "event_time": "2026-02-16T10:02:00.000Z",
            "product_id": 3,
            "brand": "dell",
            "price": 2399.99,  # >2000 ✓
            "category_code": "electronics.workstation",
            "product_details": {
                "name": "Precision Workstation",
                "description": "Professional gaming workstation"
            }
        },
        {
            "event_type": "view",
            "user_id": 99999,
            "user_session": test_session,
            "event_time": "2026-02-16T10:03:00.000Z",
            "product_id": 4,
            "brand": "alienware",
            "price": 2899.99,  # >2000 ✓
            "category_code": "electronics.desktop",
            "product_details": {
                "name": "Alienware Gaming PC",
                "description": "Ultimate gaming machine"
            }
        },
        {
            "event_type": "view",
            "user_id": 99999,
            "user_session": test_session,
            "event_time": "2026-02-16T10:04:00.000Z",
            "product_id": 5,
            "brand": "alienware",
            "price": 2499.99,  # >2000 ✓
            "category_code": "electronics.laptop",
            "product_details": {
                "name": "Alienware Laptop",
                "description": "Premium gaming laptop"
            }
        }
    ]

    # Send events to ingestion service
    print(f"\nSending {len(gaming_events)} events to ingestion service...")
    ingestion_url = "http://localhost:8010/events"

    for i, event in enumerate(gaming_events, 1):
        try:
            response = requests.post(ingestion_url, json=event, timeout=5)
            if response.status_code == 200:
                print(f"✓ Event {i}/{len(gaming_events)} sent successfully")
            else:
                print(f"✗ Event {i}/{len(gaming_events)} failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"✗ Failed to send event {i}: {e}")
            print("  Make sure ingestion service is running: docker-compose up ingest")
            return False

    # Wait for events to be processed
    print("\nWaiting 5 seconds for events to be processed...")
    time.sleep(5)

    # Check Redis for identified personas
    print(f"\nChecking Redis for personas (session: {test_session})...")
    try:
        personas_json = redis_client.hget(f"user:{test_session}", "personas")

        if personas_json:
            personas = json.loads(personas_json)
            print(f"✓ Personas identified: {personas}")

            # Verify expected personas
            if "gamer" in personas and "high value customer" in personas:
                print("✓ Expected personas found (gamer + high value customer)")
                print("\n=== Integration Test PASSED ===\n")
                return True
            else:
                print(f"✗ Expected personas not found. Got: {personas}")
                print("  Expected: ['gamer', 'high value customer']")
                return False
        else:
            print("✗ No personas found in Redis")
            print("  Check engine logs: docker-compose logs engine")
            print("  Make sure engine is running: docker-compose up engine")
            return False

    except Exception as e:
        print(f"✗ Failed to read from Redis: {e}")
        return False
    finally:
        # Cleanup test data
        redis_client.delete(f"user:{test_session}")
        redis_client.close()

if __name__ == "__main__":
    success = test_full_pipeline()
    exit(0 if success else 1)
