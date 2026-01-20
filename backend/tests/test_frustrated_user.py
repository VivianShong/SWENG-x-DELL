"""
Test: Frustrated User Journey
Demonstrates rage click detection and frustrated user classification.
"""
import requests
import time
import uuid
from datetime import datetime

API_URL = "http://localhost:8000"
TEST_USER_ID = f"frustrated_user_{int(time.time())}"
TEST_SESSION_ID = str(uuid.uuid4())


def send_event(event_type, properties=None):
    """Send an event to the API."""
    event = {
        "event_id": str(uuid.uuid4()),
        "user_id": TEST_USER_ID,
        "session_id": TEST_SESSION_ID,
        "event_type": event_type,
        "timestamp": datetime.now().isoformat() + "Z",
        "device": "mobile",
        "properties": properties or {}
    }

    response = requests.post(f"{API_URL}/event", json=event)
    print(f"  → {event_type}: {response.status_code}")
    return response


def main():
    print("\n" + "="*60)
    print("  FRUSTRATED USER JOURNEY TEST")
    print("="*60 + "\n")

    print("Simulating frustrated user behavior...\n")

    # User searches for product
    send_event("search_query", {"query": "cheap laptop"})
    time.sleep(0.5)

    # User views a product
    send_event("view_product", {
        "product_id": "p_laptop_1",
        "name": "Budget Laptop",
        "price": 499.99
    })
    time.sleep(0.5)

    # User adds to cart
    send_event("add_to_cart", {
        "product_id": "p_laptop_1",
        "quantity": 1
    })
    time.sleep(0.5)

    # User starts checkout
    send_event("checkout_start", {"cart_total": 499.99})
    time.sleep(0.5)

    # ERROR OCCURS!
    send_event("error_viewed", {
        "error_message": "Payment Gateway Timeout"
    })
    time.sleep(0.5)

    # User tries again - ANOTHER ERROR!
    send_event("error_viewed", {
        "error_message": "Credit Card Validation Failed"
    })
    time.sleep(0.5)

    # RAGE CLICK - User is frustrated!
    send_event("rage_click", {
        "element_id": "checkout_button",
        "clicks_per_second": 8,
        "x_y_coordinates": "400,500"
    })
    time.sleep(0.5)

    print(f"\n✓ Sent 7 events simulating frustrated user journey")
    print("\nWaiting for processing...")
    time.sleep(5)

    # Get context
    print("\nRetrieving user context...\n")
    response = requests.get(f"{API_URL}/context/{TEST_USER_ID}")

    if response.status_code != 200:
        print(f"❌ Failed to get context: {response.status_code}")
        return

    context = response.json()

    print("="*60)
    print("  USER CONTEXT ANALYSIS")
    print("="*60 + "\n")

    print(f"User ID: {context['user_id']}")
    print(f"Total Events: {context['total_events']}")
    print(f"Device: {context['device']}")

    print(f"\n📊 Behavioral Signals:")
    print(f"  - Error Count: {context['error_count']}")
    print(f"  - Rage Click Count: {context['rage_click_count']}")
    print(f"  - Cart Items: {context['cart_items']}")

    print(f"\n🎯 Intent Classification:")
    print(f"  - Current Intent: {context['current_intent']}")

    print(f"\n🚨 Decision Flags:")
    print(f"  - Is Frustrated: {context['is_frustrated']}")
    print(f"  - Has High Intent: {context['has_high_intent']}")
    print(f"  - Likely to Convert: {context['likely_to_convert']}")

    print("\n" + "="*60)

    # Validation
    if context['is_frustrated']:
        print("✅ FRUSTRATED USER CORRECTLY DETECTED!")
        print("\n💡 Recommended Actions:")
        print("  - Show live support chat popup")
        print("  - Display apology message")
        print("  - Offer discount code for trouble")
        print("  - Escalate to customer service")
    else:
        print("❌ Should have detected frustrated user")

    if context['error_count'] >= 2:
        print(f"\n✓ Multiple errors detected ({context['error_count']})")

    if context['rage_click_count'] > 0:
        print(f"✓ Rage clicks detected ({context['rage_click_count']})")

    print(f"\nTest User ID: {TEST_USER_ID}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
