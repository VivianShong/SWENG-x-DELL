"""
Mock data generator — streams randomized user events to the ingest API in real time.

Simulates realistic user behaviour across multiple concurrent sessions:
  - view       : user lands on a product page
  - button_press: user clicks a product link
  - cart       : user adds a product to their cart
  - buy        : user purchases a product

Usage:
  python generate_mock_data.py                     # 5 users, 1 event/sec
  python generate_mock_data.py --users 20          # 20 concurrent users
  python generate_mock_data.py --rate 0.5          # 1 event every 0.5 seconds
  python generate_mock_data.py --users 10 --rate 2 # 10 users, 1 event every 2s
  python generate_mock_data.py --duration 60       # run for 60 seconds then stop

Environment:
  INGEST_URL  Override the ingest endpoint (default: http://localhost:8010/events)
"""

import argparse
import os
import random
import string
import time
from datetime import datetime, timezone
from typing import List, Optional

import dotenv
import requests

dotenv.load_dotenv()

# ── Configuration ──────────────────────────────────────────────────────────────

INGEST_URL = os.getenv("INGEST_URL", "http://localhost:8010/events")

# All products from frontend/public/data/items.json
PRODUCTS = [
    {"id": 1,  "name": "Inspiron 15 Laptop",               "description": "15.6-inch laptop designed for everyday productivity, featuring a Full HD display, solid performance, and a lightweight design ideal for students and home users.", "price": 699.99,   "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "consumer"},
    {"id": 2,  "name": "XPS 13 Plus",                      "description": "Premium ultrabook with a sleek aluminum chassis, edge-to-edge display, and high-performance components for professionals on the go.",                        "price": 1299.99,  "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "consumer"},
    {"id": 3,  "name": "Alienware Aurora R16 Desktop",     "description": "High-performance gaming desktop built for immersive gameplay, featuring advanced cooling and support for powerful graphics cards.",                          "price": 2199.99,  "category_code": "electronics.desktop",      "brand": "alienware",  "product_category": "gaming"},
    {"id": 4,  "name": "Latitude 7440 Business Laptop",    "description": "Secure and reliable business-class laptop with enterprise-grade features, long battery life, and a compact 14-inch form factor.",                           "price": 1499.99,  "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "business"},
    {"id": 5,  "name": "UltraSharp 27 4K Monitor",         "description": "27-inch 4K UHD monitor with exceptional color accuracy and sharp detail, ideal for designers, developers, and content creators.",                           "price": 579.99,   "category_code": "electronics.monitor",      "brand": "dell",       "product_category": "business"},
    {"id": 6,  "name": "Precision 5860 Tower Workstation", "description": "Powerful workstation engineered for demanding workloads such as 3D rendering, data science, and engineering simulations.",                                  "price": 2899.99,  "category_code": "electronics.workstation",  "brand": "dell",       "product_category": "enterprise"},
    {"id": 7,  "name": "Dell Pro Wireless Keyboard and Mouse", "description": "Comfortable and reliable wireless keyboard and mouse combo designed for productivity in both home and office environments.",                          "price": 99.99,    "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "business"},
    {"id": 8,  "name": "WD19S USB-C Docking Station",     "description": "Versatile docking station that expands connectivity with multiple display outputs, USB ports, and power delivery via USB-C.",                               "price": 229.99,   "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "business"},
    {"id": 9,  "name": "Alienware 34 Curved QD-OLED Monitor", "description": "Ultra-wide curved gaming monitor with QD-OLED technology, delivering vivid colors, deep blacks, and a high refresh rate.",                           "price": 1199.99,  "category_code": "electronics.monitor",      "brand": "alienware",  "product_category": "gaming"},
    {"id": 10, "name": "PowerEdge T350 Server",            "description": "Entry-level tower server designed for small businesses, offering reliability and scalability for file sharing, backups, and applications.",                 "price": 1899.99,  "category_code": "electronics.server",       "brand": "dell",       "product_category": "enterprise"},
]

# Persona archetypes bias both category_code and product_category to produce distinct clusters
ARCHETYPES = {
    "gamer":      {"brands": ["alienware"], "categories": ["electronics.desktop", "electronics.monitor"], "product_categories": ["gaming"],      "weight": 0.25},
    "business":   {"brands": ["dell"],      "categories": ["electronics.laptop", "electronics.accessories", "electronics.monitor"], "product_categories": ["business"],    "weight": 0.30},
    "enterprise": {"brands": ["dell"],      "categories": ["electronics.workstation", "electronics.server"], "product_categories": ["enterprise"],  "weight": 0.20},
    "consumer":   {"brands": ["dell"],      "categories": ["electronics.laptop"],  "product_categories": ["consumer"],   "weight": 0.25},
}

# Event type probabilities — view is most common
EVENT_TYPE_WEIGHTS = {
    "view":         0.60,
    "button_press": 0.25,
    "cart":         0.10,
    "buy":          0.05,
}

# ── Helpers ────────────────────────────────────────────────────────────────────

def random_session_id() -> str:
    chars = string.ascii_lowercase + string.digits
    return "".join(random.choices(chars, k=11))


def random_user_id() -> int:
    return random.randint(100_000_000, 999_999_999)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def pick_product(archetype: str) -> dict:
    """Pick a product biased toward the user's archetype, with some randomness.

    75% of the time: filter by both category_code and product_category for a clean signal.
    25% of the time: pick randomly (simulates noise / cross-browsing).
    """
    spec = ARCHETYPES[archetype]
    if random.random() < 0.75:
        candidates = [
            p for p in PRODUCTS
            if (not spec["categories"] or p["category_code"] in spec["categories"])
            and p["product_category"] in spec["product_categories"]
        ]
        if candidates:
            return random.choice(candidates)
    return random.choice(PRODUCTS)


def jitter_price(price: float) -> float:
    """Slightly vary the price to simulate A/B pricing or currency fluctuation."""
    return round(price * random.uniform(0.97, 1.03), 2)


def build_event(user_id: int, session_id: str, archetype: str) -> dict:
    product = pick_product(archetype)
    event_type = random.choices(
        list(EVENT_TYPE_WEIGHTS.keys()),
        weights=list(EVENT_TYPE_WEIGHTS.values()),
        k=1
    )[0]

    event = {
        "event_time": now_iso(),
        "event_type": event_type,
        "product_id": product["id"],
        "category_code": product["category_code"],
        "product_category": product["product_category"],
        "brand": product["brand"],
        "price": jitter_price(product["price"]),
        "user_id": user_id,
        "user_session": session_id,
        "product_details": {
            "name": product["name"],
            "description": product["description"],
        },
    }

    if event_type in ("button_press", "cart", "buy"):
        event["interaction"] = {
            "type": "click",
            "target": f"product-{product['id']}",
            "product_id": product["id"],
        }

    return event


def send_event(event: dict, url: str) -> bool:
    try:
        response = requests.post(url, json=event, timeout=5)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False


# ── Main loop ──────────────────────────────────────────────────────────────────

def create_users(num_users: int) -> List[dict]:
    archetype_names = list(ARCHETYPES.keys())
    archetype_weights = [ARCHETYPES[a]["weight"] for a in archetype_names]
    users = []
    for _ in range(num_users):
        archetype = random.choices(archetype_names, weights=archetype_weights, k=1)[0]
        users.append({
            "user_id": random_user_id(),
            "session_id": random_session_id(),
            "archetype": archetype,
        })
    return users


def _send_loop(users: List[dict], rate_seconds: float, duration: Optional[float], url: str, sent: int = 0, failed: int = 0) -> tuple:
    """Inner send loop. Returns (sent, failed) counts."""
    start_time = time.time()
    try:
        while True:
            if duration and (time.time() - start_time) >= duration:
                break

            user = random.choice(users)

            # 2% chance a user starts a new session (simulates revisit / new tab)
            if random.random() < 0.02:
                user["session_id"] = random_session_id()

            event = build_event(user["user_id"], user["session_id"], user["archetype"])
            ok = send_event(event, url)

            if ok:
                sent += 1
            else:
                failed += 1

            status = "✓" if ok else "✗ FAILED"
            product_name = event["product_details"]["name"][:33]
            print(
                f"{user['archetype']:<16} "
                f"{user['user_id']:<12} "
                f"{user['session_id']:<14} "
                f"{event['event_type']:<14} "
                f"{product_name:<35} "
                f"€{event['price']:>7.2f}  {status}"
            )

            time.sleep(rate_seconds)
    except KeyboardInterrupt:
        pass

    return sent, failed


def run(num_users: int, rate_seconds: float, duration: Optional[float], url: str, seed_events: int = 0):
    print(f"Starting mock data generator")
    print(f"  Users    : {num_users}")
    print(f"  Rate     : 1 event every {rate_seconds}s ({1/rate_seconds:.1f}/s)")
    print(f"  Duration : {'unlimited (Ctrl+C to stop)' if duration is None else f'{duration}s'}")
    print(f"  Seed     : {seed_events} events at startup" if seed_events > 0 else f"  Seed     : disabled")
    print(f"  Endpoint : {url}")
    print()
    print(f"{'Archetype':<16} {'UserID':<12} {'Session':<14} {'Event':<14} {'Product':<35} {'Price':>8}  Status")
    print("-" * 110)

    sent = 0
    failed = 0

    # ── Seed burst: generate many events quickly to bootstrap clustering ────────
    if seed_events > 0:
        SEED_USERS = max(num_users, 20)
        print(f"\n── Seed burst: {seed_events} events across {SEED_USERS} users (no rate limit) ──")
        seed_user_pool = create_users(SEED_USERS)
        for _ in range(seed_events):
            user = random.choice(seed_user_pool)
            event = build_event(user["user_id"], user["session_id"], user["archetype"])
            ok = send_event(event, url)
            if ok:
                sent += 1
            else:
                failed += 1
            status = "✓" if ok else "✗ FAILED"
            product_name = event["product_details"]["name"][:33]
            print(
                f"{user['archetype']:<16} "
                f"{user['user_id']:<12} "
                f"{user['session_id']:<14} "
                f"{event['event_type']:<14} "
                f"{product_name:<35} "
                f"€{event['price']:>7.2f}  {status} [SEED]"
            )
        print(f"\n── Seed complete ({sent} sent). Switching to normal rate ──\n")

    # ── Normal continuous loop ──────────────────────────────────────────────────
    users = create_users(num_users)
    start_time = time.time()

    try:
        sent, failed = _send_loop(users, rate_seconds, duration, url, sent, failed)
    except KeyboardInterrupt:
        pass

    elapsed = time.time() - start_time
    print()
    print(f"── Summary ──────────────────────────────")
    print(f"  Runtime : {elapsed:.1f}s")
    print(f"  Sent    : {sent}")
    print(f"  Failed  : {failed}")
    print(f"  Rate    : {sent / elapsed:.2f} events/s")


# ── CLI ────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Stream mock user events to the ingest API")
    parser.add_argument("--users",       type=int,   default=5,         help="Number of simulated users (default: 5)")
    parser.add_argument("--rate",        type=float, default=1.0,       help="Seconds between events (default: 1.0)")
    parser.add_argument("--duration",    type=float, default=None,      help="Stop after N seconds (default: run forever)")
    parser.add_argument("--url",         type=str,   default=INGEST_URL, help=f"Ingest URL (default: {INGEST_URL})")
    parser.add_argument("--seed-events", type=int,   default=0,         help="Generate N events at full speed before normal operation, to bootstrap clustering (default: 0)")
    args = parser.parse_args()

    run(args.users, args.rate, args.duration, args.url, args.seed_events)
