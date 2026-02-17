"""Tests for the ingestion service API endpoints.

These are INTEGRATION tests that require the full Docker stack running.

Run with:
  python -m pytest tests/test_api_endpoints.py -v
  OR
  python tests/test_api_endpoints.py

Prerequisites:
  docker-compose up -d kafka redis ingest engine

To skip in CI:
  pytest -m "not integration"
"""

import requests
import time
import json
import sys
import pytest


def check_service_availability():
    """Check if the ingestion service is available."""
    try:
        response = requests.get("http://localhost:8010/health", timeout=2)
        return response.status_code == 200
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        return False


@pytest.mark.integration
def test_health_endpoint():
    """Test the health check endpoint."""
    print("\n=== Testing Health Endpoint ===\n")

    try:
        response = requests.get("http://localhost:8010/health", timeout=5)
    except requests.exceptions.ConnectionError as e:
        print("✗ Cannot connect to ingestion service at localhost:8010")
        print("  Make sure services are running: docker-compose up -d")
        raise Exception("Services not available. Run: docker-compose up -d") from e

    assert response.status_code == 200, f"Expected 200, got {response.status_code}"

    data = response.json()
    print(f"Health response: {data}")

    assert data["status"] == "healthy"
    assert data["service"] == "ingestion"
    assert data["redis"] in ["connected", "disconnected"]
    assert data["kafka"] == "connected"

    print("✓ Health endpoint working correctly\n")
    return True


@pytest.mark.integration
def test_post_events_endpoint():
    """Test posting events to the ingestion endpoint."""
    print("\n=== Testing POST /events Endpoint ===\n")

    test_event = {
        "event_type": "view",
        "user_id": 88888,
        "user_session": "test-api-endpoints",
        "event_time": "2026-02-16T12:00:00.000Z",
        "product_id": 1,
        "brand": "dell",
        "price": 1299.99,
        "category_code": "electronics.laptop",
        "product_details": {
            "name": "Test Laptop",
            "description": "Test laptop for API endpoint testing"
        }
    }

    response = requests.post(
        "http://localhost:8010/events",
        json=test_event,
        timeout=5
    )

    assert response.status_code == 200, f"Expected 200, got {response.status_code}"

    data = response.json()
    print(f"Post response: {data}")

    assert data["status"] == "ok"

    print("✓ POST /events endpoint working correctly\n")
    return True


@pytest.mark.integration
def test_get_personas_endpoint():
    """Test retrieving personas for a user session."""
    print("\n=== Testing GET /personas/{user_session} Endpoint ===\n")

    # Create a test session with multiple gaming events (>2000 euros each)
    test_session = f"test-personas-api-{int(time.time())}"

    print(f"Creating test session: {test_session}")

    # Send 5 gaming events all >€2000 to trigger both personas
    events = []
    for i in range(1, 6):
        event = {
            "event_type": "view",
            "user_id": 77777,
            "user_session": test_session,
            "event_time": f"2026-02-16T12:0{i}:00.000Z",
            "product_id": i,
            "brand": "alienware",
            "price": 2100 + (i * 100),  # All >2000
            "category_code": "electronics.desktop",
            "product_details": {
                "name": f"Gaming Desktop {i}",
                "description": f"High-performance gaming desktop {i}"
            }
        }
        events.append(event)

        response = requests.post("http://localhost:8010/events", json=event, timeout=5)
        assert response.status_code == 200
        print(f"  Sent event {i}/5")
        time.sleep(0.5)

    # Wait for events to be processed by engine
    print("\nWaiting 5 seconds for event processing...")
    time.sleep(5)

    # Test GET /personas endpoint
    print(f"\nQuerying personas for session: {test_session}")
    response = requests.get(f"http://localhost:8010/personas/{test_session}")

    assert response.status_code == 200, f"Expected 200, got {response.status_code}"

    data = response.json()
    print(f"Personas response: {json.dumps(data, indent=2)}")

    assert data["user_session"] == test_session
    assert "personas" in data
    assert "count" in data
    assert isinstance(data["personas"], list)

    # Should have both personas (gamer + high value customer)
    assert "gamer" in data["personas"], "Expected 'gamer' persona"
    assert "high value customer" in data["personas"], "Expected 'high value customer' persona"
    assert data["count"] == 2

    print("✓ GET /personas endpoint working correctly")
    print(f"✓ Identified personas: {data['personas']}\n")
    return True


@pytest.mark.integration
def test_get_personas_not_found():
    """Test retrieving personas for a non-existent session."""
    print("\n=== Testing GET /personas with Non-Existent Session ===\n")

    fake_session = "non-existent-session-12345"

    response = requests.get(f"http://localhost:8010/personas/{fake_session}")

    assert response.status_code == 200, f"Expected 200, got {response.status_code}"

    data = response.json()
    print(f"Response for non-existent session: {json.dumps(data, indent=2)}")

    assert data["user_session"] == fake_session
    assert data["personas"] == []
    assert data["count"] == 0
    assert "message" in data

    print("✓ Correctly returns empty personas for non-existent session\n")
    return True


@pytest.mark.integration
def test_get_summary_endpoint():
    """Test retrieving full summary for a user session."""
    print("\n=== Testing GET /summary/{user_session} Endpoint ===\n")

    # Create a test session
    test_session = f"test-summary-api-{int(time.time())}"

    print(f"Creating test session: {test_session}")

    # Send 5 gaming events
    for i in range(1, 6):
        event = {
            "event_type": "view",
            "user_id": 66666,
            "user_session": test_session,
            "event_time": f"2026-02-16T12:1{i}:00.000Z",
            "product_id": i,
            "brand": "dell",
            "price": 2200 + (i * 50),
            "category_code": "electronics.workstation",
            "product_details": {
                "name": f"Workstation {i}",
                "description": f"Professional gaming workstation {i}"
            }
        }

        response = requests.post("http://localhost:8010/events", json=event, timeout=5)
        assert response.status_code == 200
        print(f"  Sent event {i}/5")
        time.sleep(0.5)

    # Wait for processing
    print("\nWaiting 5 seconds for event processing...")
    time.sleep(5)

    # Test GET /summary endpoint
    print(f"\nQuerying summary for session: {test_session}")
    response = requests.get(f"http://localhost:8010/summary/{test_session}")

    assert response.status_code == 200, f"Expected 200, got {response.status_code}"

    data = response.json()
    print(f"Summary response: {json.dumps(data, indent=2)}")

    assert data["user_session"] == test_session
    assert "personas" in data
    assert "total_personas" in data
    assert isinstance(data["personas"], list)

    # Should have both personas
    assert "gamer" in data["personas"]
    assert "high value customer" in data["personas"]

    print("✓ GET /summary endpoint working correctly")
    print(f"✓ Summary: {data['total_personas']} personas identified\n")
    return True


@pytest.mark.integration
def test_get_summary_not_found():
    """Test retrieving summary for a non-existent session."""
    print("\n=== Testing GET /summary with Non-Existent Session ===\n")

    fake_session = "non-existent-session-67890"

    response = requests.get(f"http://localhost:8010/summary/{fake_session}")

    # Should return 404 for summary endpoint when session not found
    assert response.status_code == 404, f"Expected 404, got {response.status_code}"

    data = response.json()
    print(f"404 Response: {json.dumps(data, indent=2)}")

    assert "detail" in data
    assert fake_session in data["detail"]

    print("✓ Correctly returns 404 for non-existent session\n")
    return True


def run_all_tests():
    """Run all API endpoint tests."""
    print("\n" + "="*60)
    print("API ENDPOINTS TEST SUITE")
    print("="*60)

    # Check if services are available
    print("\nChecking service availability...")
    if not check_service_availability():
        print("\n" + "="*60)
        print("ERROR: Services Not Running")
        print("="*60)
        print("\nThe ingestion service is not available at localhost:8010")
        print("\nTo run these tests, first start the services:")
        print("  cd backend")
        print("  docker-compose up -d")
        print("\nThen run the tests again.")
        print("="*60)
        return False

    print("✓ Services are available\n")

    tests = [
        ("Health Endpoint", test_health_endpoint),
        ("POST /events", test_post_events_endpoint),
        ("GET /personas (found)", test_get_personas_endpoint),
        ("GET /personas (not found)", test_get_personas_not_found),
        ("GET /summary (found)", test_get_summary_endpoint),
        ("GET /summary (not found)", test_get_summary_not_found),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            print(f"\n{'='*60}")
            print(f"Running: {test_name}")
            print(f"{'='*60}")

            success = test_func()
            results.append((test_name, "PASSED", None))
            print(f"✓ {test_name} PASSED")

        except AssertionError as e:
            results.append((test_name, "FAILED", str(e)))
            print(f"✗ {test_name} FAILED: {e}")

        except Exception as e:
            results.append((test_name, "ERROR", str(e)))
            print(f"✗ {test_name} ERROR: {e}")

    # Print summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)

    passed = sum(1 for _, status, _ in results if status == "PASSED")
    failed = sum(1 for _, status, _ in results if status == "FAILED")
    errors = sum(1 for _, status, _ in results if status == "ERROR")

    for test_name, status, error in results:
        if status == "PASSED":
            print(f"✓ {test_name}: {status}")
        else:
            print(f"✗ {test_name}: {status}")
            if error:
                print(f"  Error: {error}")

    print(f"\nTotal: {len(results)} tests")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Errors: {errors}")

    if failed > 0 or errors > 0:
        print("\n✗ SOME TESTS FAILED")
        return False
    else:
        print("\n✓ ALL TESTS PASSED")
        return True


if __name__ == "__main__":
    try:
        success = run_all_tests()
        exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        exit(1)
    except Exception as e:
        print(f"\n\nFatal error: {e}")
        exit(1)
