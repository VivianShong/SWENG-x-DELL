"""
End-to-end test for the complete event pipeline.
Tests: Event ingestion → Kafka → Processing → Redis → Context retrieval
"""
import requests
import time
import uuid
from datetime import datetime

API_URL = "http://localhost:8000"
TEST_USER_ID = f"test_user_{int(time.time())}"
TEST_SESSION_ID = str(uuid.uuid4())


def send_event(event_type, properties=None):
    """Send an event to the API."""
    event = {
        "event_id": str(uuid.uuid4()),
        "user_id": TEST_USER_ID,
        "session_id": TEST_SESSION_ID,
        "event_type": event_type,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "device": "desktop",
        "properties": properties or {}
    }

    response = requests.post(f"{API_URL}/event", json=event)
    print(f"✓ Sent {event_type}: {response.status_code} - {response.json()}")
    return response


def get_context():
    """Get user context from API."""
    response = requests.get(f"{API_URL}/context/{TEST_USER_ID}")
    return response


def get_session_events():
    """Get session events from API."""
    response = requests.get(f"{API_URL}/session/{TEST_SESSION_ID}/events")
    return response


def print_separator(title):
    """Print a nice separator."""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


def main():
    print_separator("END-TO-END PIPELINE TEST")

    # Test 1: Health Check
    print_separator("1. Health Check")
    response = requests.get(f"{API_URL}/health")
    health = response.json()
    print(f"Status: {health['status']}")
    print(f"Redis: {'✓' if health['redis_connected'] else '✗'}")
    print(f"Kafka: {'✓' if health['kafka_connected'] else '✗'}")

    if health['status'] != 'healthy':
        print("\n❌ Services not healthy! Exiting.")
        return

    # Test 2: Send Events (Simulate a user journey)
    print_separator("2. Sending Events (Simulated Journey)")

    # User searches for a product
    send_event("search_query", {"query": "running shoes"})
    time.sleep(0.5)

    # User views products
    send_event("view_product", {
        "product_id": "p_101",
        "name": "Nike Air Zoom",
        "price": 120.00
    })
    time.sleep(0.5)

    send_event("view_product", {
        "product_id": "p_102",
        "name": "Adidas Ultraboost",
        "price": 180.00
    })
    time.sleep(0.5)

    send_event("view_product", {
        "product_id": "p_103",
        "name": "Puma RS-X",
        "price": 110.00
    })
    time.sleep(0.5)

    # User reads reviews
    send_event("read_reviews", {"product_id": "p_101"})
    time.sleep(0.5)

    # User adds to cart
    send_event("add_to_cart", {
        "product_id": "p_101",
        "quantity": 1
    })
    time.sleep(0.5)

    print(f"\n✓ Sent 6 events for user {TEST_USER_ID}")

    # Test 3: Wait for processing
    print_separator("3. Waiting for Event Processing")
    print("Waiting 5 seconds for ingestion service to process events...")
    time.sleep(5)

    # Test 4: Retrieve User Context
    print_separator("4. Retrieving User Context")

    context_response = get_context()

    if context_response.status_code == 404:
        print("❌ User context not found!")
        print("This might mean:")
        print("  - Ingestion service is not processing events")
        print("  - Events are not reaching Kafka")
        print("  - Redis is not storing the context")
        return

    if context_response.status_code != 200:
        print(f"❌ Error retrieving context: {context_response.status_code}")
        print(context_response.text)
        return

    context = context_response.json()

    print("✓ User Context Retrieved Successfully!\n")
    print(f"User ID: {context['user_id']}")
    print(f"Total Events: {context['total_events']}")
    print(f"Session Count: {context['session_count']}")
    print(f"Device: {context['device']}")
    print(f"\nBehavioral Signals:")
    print(f"  - Product Views: {context['product_views']}")
    print(f"  - Searches: {context['searches']}")
    print(f"  - Cart Items: {context['cart_items']}")
    print(f"\nIntent Classification:")
    print(f"  - Current Intent: {context['current_intent']}")
    print(f"\nDecision Flags:")
    print(f"  - Is Frustrated: {context['is_frustrated']}")
    print(f"  - Has High Intent: {context['has_high_intent']}")
    print(f"  - Likely to Convert: {context['likely_to_convert']}")

    # Test 5: Retrieve Session Events
    print_separator("5. Retrieving Session Events")

    session_response = get_session_events()

    if session_response.status_code != 200:
        print(f"❌ Error retrieving session events: {session_response.status_code}")
        return

    events = session_response.json()
    print(f"✓ Retrieved {len(events)} events from session\n")

    for i, event in enumerate(events, 1):
        print(f"{i}. {event['event_type']} at {event['timestamp']}")

    # Test 6: Validation
    print_separator("6. Validation")

    validations = []

    # Check total events
    if context['total_events'] == 6:
        validations.append(("✓", "Total events matches (6)"))
    else:
        validations.append(("✗", f"Total events mismatch: expected 6, got {context['total_events']}"))

    # Check product views
    if len(context['product_views']) == 3:
        validations.append(("✓", "Product views count correct (3)"))
    else:
        validations.append(("✗", f"Product views mismatch: expected 3, got {len(context['product_views'])}"))

    # Check searches
    if len(context['searches']) == 1:
        validations.append(("✓", "Search count correct (1)"))
    else:
        validations.append(("✗", f"Search count mismatch: expected 1, got {len(context['searches'])}"))

    # Check cart items
    if len(context['cart_items']) == 1:
        validations.append(("✓", "Cart items correct (1)"))
    else:
        validations.append(("✗", f"Cart items mismatch: expected 1, got {len(context['cart_items'])}"))

    # Check intent (should be HIGH_PURCHASE_INTENT: 3+ views + item in cart)
    if context['has_high_intent']:
        validations.append(("✓", "High intent flag set correctly"))
    else:
        validations.append(("✗", f"High intent should be true (3 views + cart item), current intent: {context['current_intent']}"))

    # Check likely to convert
    if context['likely_to_convert']:
        validations.append(("✓", "Likely to convert flag set correctly"))
    else:
        validations.append(("✗", "Likely to convert should be true"))

    # Check session events
    if len(events) == 6:
        validations.append(("✓", "Session events stored correctly (6)"))
    else:
        validations.append(("✗", f"Session events mismatch: expected 6, got {len(events)}"))

    for icon, msg in validations:
        print(f"{icon} {msg}")

    # Final result
    print_separator("RESULT")

    passed = all(v[0] == "✓" for v in validations)

    if passed:
        print("✅ ALL TESTS PASSED!")
        print("\nThe complete pipeline is working:")
        print("  Browser → API → Kafka → Ingestion → Redis → API")
    else:
        print("⚠️  SOME TESTS FAILED")
        print("Check the logs for more details:")
        print("  docker-compose logs ingestion")
        print("  docker-compose logs api")

    print(f"\nTest User ID: {TEST_USER_ID}")
    print(f"Test Session ID: {TEST_SESSION_ID}")


if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("\n❌ Cannot connect to API!")
        print("Make sure services are running: docker-compose up -d")
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
