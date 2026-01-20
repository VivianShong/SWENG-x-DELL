import time
import random
import uuid
import json
import requests
from datetime import datetime, timedelta
from faker import Faker

# --- CONFIGURATION ---
API_URL = "http://localhost:8000/event" # Change this to your real API address
DRY_RUN = True  # Set to False to actually SEND data. True just prints it.

fake = Faker()

# --- DATA POOLS ---
PRODUCTS = [
    {"id": "p_101", "name": "Nike Air Zoom", "category": "shoes", "price": 120.00},
    {"id": "p_102", "name": "Adidas Ultraboost", "category": "shoes", "price": 180.00},
    {"id": "p_103", "name": "Apple MacBook Pro", "category": "electronics", "price": 2000.00},
    {"id": "p_104", "name": "Logitech MX Master", "category": "electronics", "price": 99.00},
    {"id": "p_105", "name": "Hydroflask 32oz", "category": "accessories", "price": 45.00},
]

SEARCH_TERMS = ["running shoes", "cheap laptop", "water bottle", "gaming mouse", "gifts for dad"]
FILTERS = [{"price_range": "100-200"}, {"color": "black"}, {"brand": "Nike"}, {"rating": "4+"}]
ERRORS = ["Payment Gateway Timeout", "Coupon Invalid", "Out of Stock"]

class UserSession:
    def __init__(self):
        self.user_id = f"u_{random.randint(1000, 9999)}"
        self.session_id = str(uuid.uuid4())
        self.device = random.choice(["mobile", "desktop", "tablet"])
        self.start_time = datetime.utcnow()
        self.event_count = 0

    def create_event(self, event_type, properties=None):
        """Standard Envelope Wrapper"""
        self.event_count += 1
        # Simulate time moving forward 2-10 seconds per event
        current_time = self.start_time + timedelta(seconds=self.event_count * random.randint(2, 10))
        
        event = {
            "event_id": str(uuid.uuid4()),
            "user_id": self.user_id,
            "session_id": self.session_id, # CRITICAL: Links these events together
            "event_type": event_type,
            "timestamp": current_time.isoformat(),
            "device": self.device,
            "properties": properties or {}
        }
        return event

def generate_journey():
    """
    Creates a coherent story for one user session.
    """
    session = UserSession()
    journey_type = random.choice(["buyer", "browser", "frustrated_user"])
    events = []

    print(f"\n--- Spawning {journey_type} session ({session.user_id}) ---")

    # 1. EVERYONE starts with a Page View or Search
    if random.random() > 0.5:
        # Search Entry
        term = random.choice(SEARCH_TERMS)
        events.append(session.create_event("search_query", {"query": term}))
        # Sort/Filter often follows search
        if random.random() > 0.5:
            events.append(session.create_event("filter_applied", random.choice(FILTERS)))
        if random.random() > 0.5:
            events.append(session.create_event("sort_changed", {"sort_by": "price_asc"}))
    else:
        # Direct Traffic Entry
        events.append(session.create_event("page_view", {"url": "/home", "referrer": "google"}))

    # 2. PRODUCT BROWSING
    # Pick a random product to focus on
    product = random.choice(PRODUCTS)
    
    # View Product
    events.append(session.create_event("view_product", {
        "product_id": product["id"], 
        "name": product["name"],
        "price": product["price"]
    }))

    # 3. BRANCHING PATHS based on Persona
    if journey_type == "buyer":
        # They simulate reading reviews
        events.append(session.create_event("read_reviews", {"product_id": product["id"]}))
        # Add to cart
        events.append(session.create_event("add_to_cart", {"product_id": product["id"], "quantity": 1}))
        # Checkout
        events.append(session.create_event("checkout_start", {"cart_total": product["price"]}))
        events.append(session.create_event("purchase_completed", {"order_id": f"ord_{random.randint(100,999)}"}))

    elif journey_type == "frustrated_user":
        # They try to add to cart...
        events.append(session.create_event("add_to_cart", {"product_id": product["id"]}))
        # ERROR!
        error_msg = random.choice(ERRORS)
        events.append(session.create_event("error_viewed", {"error_message": error_msg}))
        # RAGE CLICK (The signal you asked for)
        events.append(session.create_event("rage_click", {
            "element_id": "checkout_button", 
            "clicks_per_second": 8,
            "x_y_coordinates": "400,500"
        }))
        # They leave angrily (no more events)

    elif journey_type == "browser":
        # They just look at more stuff
        for _ in range(3):
            p = random.choice(PRODUCTS)
            events.append(session.create_event("view_product", {"product_id": p["id"], "name": p["name"]}))
        # Maybe they copy text to price compare
        events.append(session.create_event("copy_text", {"text_copied": p["name"]}))

    return events

# --- EXECUTION ---
if __name__ == "__main__":
    while True:
        # 1. Generate a full user story
        session_events = generate_journey()
        
        # 2. Send events one by one (to mimic real time)
        for event in session_events:
            if DRY_RUN:
                # Print nicely to console
                print(f"[{event['timestamp']}] {event['user_id']} -> {event['event_type']}")
                if event['event_type'] == "rage_click":
                    print(f"   🔥 RAGE CLICK DETECTED ON {event['properties']['element_id']}!")
            else:
                # Send to API
                try:
                    requests.post(API_URL, json=event)
                except:
                    print("API Offline")
            
            # Fast forward sleep (0.5s instead of real 10s)
            time.sleep(0.5)
        
        print("------------------------------------------------")
        time.sleep(2) # Pause between users