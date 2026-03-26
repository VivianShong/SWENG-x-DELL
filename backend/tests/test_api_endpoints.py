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

# How long to wait for the engine batch to flush (batch timeout = 5s + poll window)
_ENGINE_WAIT_SECS = 12

BASE_URL = "http://localhost:8010"


def _cookies_for(user_id, session_id):
    """Return a cookie dict with session_id and user_id for authenticated requests."""
    return {"session_id": session_id, "user_id": str(user_id)}


def check_service_availability():
    """Check if the ingestion service is available."""
    try:
        response = requests.get("http://localhost:8010/health", timeout=2)
        return response.status_code == 200
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        return False


pytestmark = pytest.mark.skipif(
    not check_service_availability(),
    reason="Ingestion service not running at localhost:8010 — start with: docker-compose up -d",
)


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

    cookies = _cookies_for(test_event["user_id"], test_event["user_session"])
    response = requests.post(
        f"{BASE_URL}/events",
        json=test_event,
        cookies=cookies,
        timeout=5
    )

    assert response.status_code == 200, f"Expected 200, got {response.status_code}"

    data = response.json()
    print(f"Post response: {data}")

    assert data["status"] == "ok"

    print("✓ POST /events endpoint working correctly\n")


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

        cookies = _cookies_for(event["user_id"], test_session)
        response = requests.post(f"{BASE_URL}/events", json=event, cookies=cookies, timeout=5)
        assert response.status_code == 200
        print(f"  Sent event {i}/5")
        time.sleep(0.5)

    # Wait for engine batch to flush (batch timeout = 5s + poll window)
    print(f"\nWaiting {_ENGINE_WAIT_SECS}s for engine batch to flush...")
    time.sleep(_ENGINE_WAIT_SECS)

    # Test GET /personas endpoint
    print(f"\nQuerying personas for session: {test_session}")
    response = requests.get(f"{BASE_URL}/personas/{test_session}")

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

        cookies = _cookies_for(event["user_id"], test_session)
        response = requests.post(f"{BASE_URL}/events", json=event, cookies=cookies, timeout=5)
        assert response.status_code == 200
        print(f"  Sent event {i}/5")
        time.sleep(0.5)

    # Wait for engine batch to flush
    print(f"\nWaiting {_ENGINE_WAIT_SECS}s for engine batch to flush...")
    time.sleep(_ENGINE_WAIT_SECS)

    # Test GET /summary endpoint
    print(f"\nQuerying summary for session: {test_session}")
    response = requests.get(f"{BASE_URL}/summary/{test_session}")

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


@pytest.mark.integration
def test_get_sessions_endpoint():
    """Test retrieving all sessions grouped by user_id."""
    print("\n=== Testing GET /sessions Endpoint ===\n")

    # Create a test session so there is at least one in Redis
    test_session = f"test-sessions-{int(time.time())}"
    test_user_id = 55555

    print(f"Creating test session: {test_session} (user_id={test_user_id})")

    for i in range(1, 6):
        event = {
            "event_type": "view",
            "user_id": test_user_id,
            "user_session": test_session,
            "event_time": f"2026-02-16T13:0{i}:00.000Z",
            "product_id": i,
            "brand": "alienware",
            "price": 2500 + (i * 100),
            "category_code": "electronics.desktop",
            "product_details": {
                "name": f"Gaming PC {i}",
                "description": f"High-performance gaming desktop {i}"
            }
        }
        cookies = _cookies_for(event["user_id"], test_session)
        response = requests.post(f"{BASE_URL}/events", json=event, cookies=cookies, timeout=5)
        assert response.status_code == 200
        print(f"  Sent event {i}/5")
        time.sleep(0.5)

    print(f"\nWaiting {_ENGINE_WAIT_SECS}s for engine batch to flush...")
    time.sleep(_ENGINE_WAIT_SECS)

    response = requests.get(f"{BASE_URL}/sessions", timeout=5)

    assert response.status_code == 200, f"Expected 200, got {response.status_code}"

    data = response.json()
    print(f"Sessions response: {json.dumps(data, indent=2)}")

    # Top-level structure
    assert "users" in data
    assert "total_users" in data
    assert "total_sessions" in data
    assert "cache_latency_ms" in data
    assert isinstance(data["users"], list)
    assert data["total_users"] >= 1
    assert data["total_sessions"] >= 1

    # Find the user we just created
    matching_users = [u for u in data["users"] if u["user_id"] == test_user_id]
    assert len(matching_users) == 1, f"Expected user {test_user_id} in response"

    user = matching_users[0]
    assert "sessions" in user
    assert "total_sessions" in user
    assert user["total_sessions"] == len(user["sessions"])

    # Find the specific session
    matching_sessions = [s for s in user["sessions"] if s["user_session"] == test_session]
    assert len(matching_sessions) == 1, f"Expected session {test_session} in response"

    session = matching_sessions[0]
    assert session["user_id"] == test_user_id
    assert "personas" in session
    assert "statistics" in session
    assert "last_updated" in session

    # Sessions should be sorted newest first
    if len(user["sessions"]) > 1:
        for i in range(len(user["sessions"]) - 1):
            assert user["sessions"][i]["last_updated"] >= user["sessions"][i + 1]["last_updated"], \
                "Sessions should be sorted by last_updated descending"

    print("✓ GET /sessions endpoint working correctly")
    print(f"✓ Found {data['total_users']} users with {data['total_sessions']} total sessions\n")
    return True


@pytest.mark.integration
def test_api_response_time_metrics():
    """Test that all API endpoints respond within acceptable time thresholds."""
    print("\n=== Testing API Response Time Metrics ===\n")

    THRESHOLDS_MS = {
        "GET /health":                  200,
        "POST /events":                 500,
        "GET /personas/{user_session}": 200,
        "GET /summary/{user_session}":  200,
        "GET /sessions":                500,
    }

    test_session = f"test-timing-{int(time.time())}"

    # Seed one event so persona/summary/sessions queries hit real data
    seed_event = {
        "event_type": "view",
        "user_id": 44444,
        "user_session": test_session,
        "event_time": "2026-02-16T14:00:00.000Z",
        "product_id": 1,
        "brand": "dell",
        "price": 999.99,
        "category_code": "electronics.laptop",
        "product_details": {"name": "Timing Test Laptop", "description": "Used for timing tests"}
    }
    cookies = _cookies_for(seed_event["user_id"], test_session)
    requests.post(f"{BASE_URL}/events", json=seed_event, cookies=cookies, timeout=5)
    time.sleep(2)  # Brief wait; personas not required for timing test

    results = {}

    # GET /health
    start = time.time()
    response = requests.get(f"{BASE_URL}/health", timeout=5)
    elapsed_ms = (time.time() - start) * 1000
    assert response.status_code == 200
    results["GET /health"] = elapsed_ms
    print(f"  GET /health:                  {elapsed_ms:.1f}ms  (threshold: {THRESHOLDS_MS['GET /health']}ms)")

    # POST /events
    start = time.time()
    response = requests.post(f"{BASE_URL}/events", json=seed_event, cookies=cookies, timeout=5)
    elapsed_ms = (time.time() - start) * 1000
    assert response.status_code == 200
    results["POST /events"] = elapsed_ms
    print(f"  POST /events:                 {elapsed_ms:.1f}ms  (threshold: {THRESHOLDS_MS['POST /events']}ms)")

    # GET /personas/{user_session}
    start = time.time()
    response = requests.get(f"{BASE_URL}/personas/{test_session}", timeout=5)
    elapsed_ms = (time.time() - start) * 1000
    assert response.status_code == 200
    results["GET /personas/{user_session}"] = elapsed_ms
    print(f"  GET /personas/{{session}}:      {elapsed_ms:.1f}ms  (threshold: {THRESHOLDS_MS['GET /personas/{user_session}']}ms)")

    # GET /summary/{user_session} — may 404 if engine hasn't processed yet, that's fine
    start = time.time()
    response = requests.get(f"{BASE_URL}/summary/{test_session}", timeout=5)
    elapsed_ms = (time.time() - start) * 1000
    assert response.status_code in (200, 404)
    results["GET /summary/{user_session}"] = elapsed_ms
    print(f"  GET /summary/{{session}}:       {elapsed_ms:.1f}ms  (threshold: {THRESHOLDS_MS['GET /summary/{user_session}']}ms)")

    # GET /sessions
    start = time.time()
    response = requests.get(f"{BASE_URL}/sessions", timeout=5)
    elapsed_ms = (time.time() - start) * 1000
    assert response.status_code == 200
    results["GET /sessions"] = elapsed_ms
    print(f"  GET /sessions:                {elapsed_ms:.1f}ms  (threshold: {THRESHOLDS_MS['GET /sessions']}ms)")

    # Assert all endpoints are within threshold
    print()
    failed = []
    for endpoint, elapsed in results.items():
        threshold = THRESHOLDS_MS[endpoint]
        if elapsed > threshold:
            failed.append(f"{endpoint}: {elapsed:.1f}ms exceeded {threshold}ms threshold")
            print(f"  ✗ {endpoint}: {elapsed:.1f}ms > {threshold}ms")
        else:
            print(f"  ✓ {endpoint}: {elapsed:.1f}ms within {threshold}ms")

    assert not failed, "Response time thresholds exceeded:\n" + "\n".join(failed)

    print("\n✓ All endpoints within response time thresholds\n")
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
        ("GET /sessions", test_get_sessions_endpoint),
        ("Response Time Metrics", test_api_response_time_metrics),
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
