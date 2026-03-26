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
    # --- Original 10 ---
    {"id": 1,  "name": "Inspiron 15 Laptop",                      "description": "15.6-inch laptop designed for everyday productivity, featuring a Full HD display, solid performance, and a lightweight design ideal for students and home users.", "price": 699.99,   "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "consumer"},
    {"id": 2,  "name": "XPS 13 Plus",                             "description": "Premium ultrabook with a sleek aluminum chassis, edge-to-edge display, and high-performance components for professionals on the go.",                        "price": 1299.99,  "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "consumer"},
    {"id": 3,  "name": "Alienware Aurora R16 Desktop",            "description": "High-performance gaming desktop built for immersive gameplay, featuring advanced cooling and support for powerful graphics cards.",                          "price": 2199.99,  "category_code": "electronics.desktop",      "brand": "alienware",  "product_category": "gaming"},
    {"id": 4,  "name": "Latitude 7440 Business Laptop",           "description": "Secure and reliable business-class laptop with enterprise-grade features, long battery life, and a compact 14-inch form factor.",                           "price": 1499.99,  "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "business"},
    {"id": 5,  "name": "UltraSharp 27 4K Monitor",                "description": "27-inch 4K UHD monitor with exceptional color accuracy and sharp detail, ideal for designers, developers, and content creators.",                           "price": 579.99,   "category_code": "electronics.monitor",      "brand": "dell",       "product_category": "business"},
    {"id": 6,  "name": "Precision 5860 Tower Workstation",        "description": "Powerful workstation engineered for demanding workloads such as 3D rendering, data science, and engineering simulations.",                                  "price": 2899.99,  "category_code": "electronics.workstation",  "brand": "dell",       "product_category": "enterprise"},
    {"id": 7,  "name": "Dell Pro Wireless Keyboard and Mouse",    "description": "Comfortable and reliable wireless keyboard and mouse combo designed for productivity in both home and office environments.",                                "price": 99.99,    "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "business"},
    {"id": 8,  "name": "WD19S USB-C Docking Station",            "description": "Versatile docking station that expands connectivity with multiple display outputs, USB ports, and power delivery via USB-C.",                               "price": 229.99,   "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "business"},
    {"id": 9,  "name": "Alienware 34 Curved QD-OLED Monitor",    "description": "Ultra-wide curved gaming monitor with QD-OLED technology, delivering vivid colors, deep blacks, and a high refresh rate.",                               "price": 1199.99,  "category_code": "electronics.monitor",      "brand": "alienware",  "product_category": "gaming"},
    {"id": 10, "name": "PowerEdge T350 Server",                   "description": "Entry-level tower server designed for small businesses, offering reliability and scalability for file sharing, backups, and applications.",                 "price": 1899.99,  "category_code": "electronics.server",       "brand": "dell",       "product_category": "enterprise"},
    # --- Consumer laptops ---
    {"id": 11, "name": "Inspiron 14 2-in-1 Laptop",              "description": "Flexible 14-inch 2-in-1 touchscreen laptop that converts between laptop, tent, and tablet modes, great for students and casual users.",                   "price": 649.99,   "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "consumer"},
    {"id": 12, "name": "Inspiron 16 Plus Laptop",                 "description": "16-inch high-performance laptop with a large display and powerful CPU, perfect for creatives and multitaskers who need extra screen space.",               "price": 899.99,   "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "consumer"},
    {"id": 13, "name": "Inspiron 13 Laptop",                      "description": "Compact and lightweight 13-inch laptop ideal for everyday tasks, with a slim profile and all-day battery life.",                                           "price": 549.99,   "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "consumer"},
    {"id": 14, "name": "XPS 15 Laptop",                           "description": "15-inch powerhouse laptop with InfinityEdge display, NVIDIA discrete graphics, and premium build quality for creative professionals.",                    "price": 1899.99,  "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "consumer"},
    {"id": 15, "name": "XPS 17 Laptop",                           "description": "17-inch desktop-replacement laptop with an expansive InfinityEdge display and workstation-class performance in a portable form factor.",                  "price": 2299.99,  "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "consumer"},
    {"id": 16, "name": "XPS 14 Laptop",                           "description": "14-inch premium laptop balancing portability and power, featuring OLED display options and dedicated graphics in a thin chassis.",                        "price": 1499.99,  "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "consumer"},
    # --- Gaming laptops ---
    {"id": 17, "name": "Alienware m16 R2 Gaming Laptop",          "description": "High-performance 16-inch gaming laptop with the latest Intel Core HX processor, NVIDIA GeForce RTX graphics, and advanced thermal design.",             "price": 2499.99,  "category_code": "electronics.laptop",       "brand": "alienware",  "product_category": "gaming"},
    {"id": 18, "name": "Alienware m18 R2 Gaming Laptop",          "description": "The ultimate 18-inch gaming laptop with desktop-class performance, Cherry MX Ultra Low Profile keyboard, and dual Thunderbolt 4 ports.",                 "price": 3199.99,  "category_code": "electronics.laptop",       "brand": "alienware",  "product_category": "gaming"},
    {"id": 19, "name": "Alienware x14 R2 Gaming Laptop",          "description": "World's thinnest 14-inch gaming laptop with dedicated NVIDIA graphics, fast display, and Alienware Command Center software.",                            "price": 1799.99,  "category_code": "electronics.laptop",       "brand": "alienware",  "product_category": "gaming"},
    {"id": 20, "name": "Alienware x16 R2 Gaming Laptop",          "description": "16-inch premium gaming laptop featuring QHD+ display at 240Hz, powerful GPU options, and Alienware's signature industrial design.",                      "price": 2799.99,  "category_code": "electronics.laptop",       "brand": "alienware",  "product_category": "gaming"},
    # --- Business laptops ---
    {"id": 21, "name": "Latitude 5540 Business Laptop",           "description": "15-inch business laptop with strong security features, optional 4G LTE connectivity, and a MIL-SPEC tested chassis for durability.",                     "price": 999.99,   "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "business"},
    {"id": 22, "name": "Latitude 9440 2-in-1 Laptop",             "description": "Premium 14-inch 2-in-1 business laptop with AI-based collaboration features, long battery life, and Intel vPro for enterprise manageability.",           "price": 1899.99,  "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "business"},
    {"id": 23, "name": "Vostro 15 3000 Laptop",                   "description": "Affordable and reliable 15-inch laptop built for small business owners, with essential productivity features at an accessible price.",                    "price": 499.99,   "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "consumer"},
    {"id": 24, "name": "Vostro 14 5000 Laptop",                   "description": "14-inch business-class laptop with thin and light design, fingerprint reader, and backlit keyboard for productive work anywhere.",                        "price": 799.99,   "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "consumer"},
    # --- Desktops ---
    {"id": 25, "name": "Inspiron Desktop 3030",                   "description": "Compact and affordable desktop PC for home and family use, with easy upgradeability and support for multiple displays.",                                  "price": 599.99,   "category_code": "electronics.desktop",      "brand": "dell",       "product_category": "consumer"},
    {"id": 26, "name": "XPS Desktop 8960",                        "description": "High-performance desktop with Intel Core i9 processor, discrete NVIDIA graphics, and tool-less design for easy upgrades.",                               "price": 1499.99,  "category_code": "electronics.desktop",      "brand": "dell",       "product_category": "consumer"},
    {"id": 27, "name": "OptiPlex 7010 Desktop",                   "description": "Reliable business desktop with enterprise security, manageability features, and multiple form factor options for any workspace.",                         "price": 899.99,   "category_code": "electronics.desktop",      "brand": "dell",       "product_category": "business"},
    {"id": 28, "name": "Alienware Aurora R15 Desktop",            "description": "Previous-generation Alienware gaming tower with Legend 2.0 design, tool-less chassis, and high-end GPU support for serious gamers.",                    "price": 1999.99,  "category_code": "electronics.desktop",      "brand": "alienware",  "product_category": "gaming"},
    {"id": 29, "name": "Precision 3660 Tower Workstation",        "description": "Entry-level tower workstation certified for professional applications, offering ISV-certified performance for CAD, design, and analysis.",               "price": 1799.99,  "category_code": "electronics.workstation",  "brand": "dell",       "product_category": "enterprise"},
    # --- Monitors ---
    {"id": 30, "name": "UltraSharp 32 4K Monitor",                "description": "32-inch 4K UHD monitor with USB-C connectivity, built-in KVM switch, and factory-calibrated color accuracy for professional use.",                      "price": 799.99,   "category_code": "electronics.monitor",      "brand": "dell",       "product_category": "business"},
    {"id": 31, "name": "UltraSharp 24 FHD Monitor",               "description": "24-inch Full HD monitor with IPS panel, adjustable stand, and wide color coverage, suitable for everyday business use.",                                 "price": 299.99,   "category_code": "electronics.monitor",      "brand": "dell",       "product_category": "business"},
    {"id": 32, "name": "Alienware 27 360Hz Gaming Monitor",       "description": "Fast 27-inch FHD gaming monitor with 360Hz refresh rate and 1ms response time, optimised for competitive esports.",                                      "price": 699.99,   "category_code": "electronics.monitor",      "brand": "alienware",  "product_category": "gaming"},
    {"id": 33, "name": "Dell P2422H 24 Monitor",                  "description": "24-inch Full HD monitor with ComfortView Plus for reduced blue light, height-adjustable stand, and daisy-chain support.",                                 "price": 249.99,   "category_code": "electronics.monitor",      "brand": "dell",       "product_category": "business"},
    {"id": 34, "name": "Dell S2722DC 27 USB-C Monitor",           "description": "27-inch QHD monitor with USB-C connectivity that charges your laptop while you work, and built-in speakers.",                                             "price": 429.99,   "category_code": "electronics.monitor",      "brand": "dell",       "product_category": "business"},
    {"id": 35, "name": "Alienware 25 Gaming Monitor",             "description": "25-inch FHD gaming monitor with 240Hz refresh rate and NVIDIA G-SYNC compatibility for smooth, tear-free gaming.",                                        "price": 449.99,   "category_code": "electronics.monitor",      "brand": "alienware",  "product_category": "gaming"},
    {"id": 36, "name": "UltraSharp 49 Curved Monitor",            "description": "49-inch dual QHD curved monitor that replaces two 27-inch displays, with USB-C and built-in KVM for multi-device workflows.",                            "price": 1299.99,  "category_code": "electronics.monitor",      "brand": "dell",       "product_category": "enterprise"},
    # --- Mobile workstations ---
    {"id": 37, "name": "Precision 3580 Mobile Workstation",       "description": "15-inch mobile workstation with ISV-certified graphics, Intel vPro, and professional-grade performance in a compact chassis.",                           "price": 1299.99,  "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "enterprise"},
    {"id": 38, "name": "Precision 7680 Mobile Workstation",       "description": "High-end 16-inch mobile workstation with NVIDIA RTX professional graphics, ECC memory support, and extreme CPU performance.",                            "price": 2499.99,  "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "enterprise"},
    {"id": 39, "name": "Precision 5680 Mobile Workstation",       "description": "16-inch thin and light mobile workstation with OLED display option, NVIDIA RTX graphics, and sleek premium design.",                                     "price": 1999.99,  "category_code": "electronics.laptop",       "brand": "dell",       "product_category": "enterprise"},
    {"id": 40, "name": "Precision 7865 Tower Workstation",        "description": "AMD-powered tower workstation with support for dual NVIDIA RTX GPUs, massive RAM capacity, and PCIe Gen 4 storage.",                                     "price": 2299.99,  "category_code": "electronics.workstation",  "brand": "dell",       "product_category": "enterprise"},
    # --- Servers ---
    {"id": 41, "name": "PowerEdge R350 Rack Server",              "description": "1U rack server ideal for remote and branch offices, delivering reliable performance for virtualisation and edge workloads.",                              "price": 2499.99,  "category_code": "electronics.server",       "brand": "dell",       "product_category": "enterprise"},
    {"id": 42, "name": "PowerEdge T550 Tower Server",             "description": "Mid-range tower server with scalable storage, dual-socket Intel Xeon support, and flexible I/O for growing businesses.",                                  "price": 2999.99,  "category_code": "electronics.server",       "brand": "dell",       "product_category": "enterprise"},
    {"id": 43, "name": "PowerEdge R650xs Rack Server",            "description": "2U rack server built for data centre workloads, supporting NVMe storage, high-speed networking, and GPU accelerators.",                                   "price": 3999.99,  "category_code": "electronics.server",       "brand": "dell",       "product_category": "enterprise"},
    # --- Accessories ---
    {"id": 44, "name": "Dell Premier Wireless Mouse MS900",       "description": "Premium wireless mouse with 8-way scroll wheel, multi-device Bluetooth pairing, and rechargeable battery.",                                              "price": 79.99,    "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "business"},
    {"id": 45, "name": "Dell 4K Webcam WB7022",                   "description": "4K Ultra HD webcam with AI auto-framing, noise-cancelling microphone, and magnetic mount for home office and hybrid work.",                              "price": 179.99,   "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "business"},
    {"id": 46, "name": "Dell Thunderbolt Dock WD22TB4",           "description": "Thunderbolt 4 docking station with up to four 4K displays, 90W laptop charging, and a single cable connection.",                                         "price": 299.99,   "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "business"},
    {"id": 47, "name": "Dell UltraSharp Webcam",                  "description": "Sony STARVIS sensor webcam delivering sharp video in low light, with magnetic attach for UltraSharp monitors.",                                          "price": 149.99,   "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "business"},
    {"id": 48, "name": "Alienware Tri-Mode Wireless Gaming Mouse", "description": "Versatile gaming mouse with tri-mode wireless connectivity, adjustable weight system, and per-zone RGB lighting.",                                    "price": 99.99,    "category_code": "electronics.accessories",  "brand": "alienware",  "product_category": "gaming"},
    {"id": 49, "name": "Alienware AW520H Gaming Headset",         "description": "Wired surround sound gaming headset with 3D audio, noise-cancelling flip microphone, and memory foam ear cushions.",                                    "price": 129.99,   "category_code": "electronics.accessories",  "brand": "alienware",  "product_category": "gaming"},
    {"id": 50, "name": "Dell Premier Wireless Keyboard KB900",    "description": "Slim wireless keyboard with backlit keys, multi-device connectivity, and rechargeable battery for a clutter-free desk.",                                 "price": 59.99,    "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "business"},
    {"id": 51, "name": "Alienware Pro Wireless Gaming Keyboard",  "description": "Full-size wireless gaming keyboard with Cherry MX Red switches, per-key RGB lighting, and ultra-low latency wireless.",                                  "price": 149.99,   "category_code": "electronics.accessories",  "brand": "alienware",  "product_category": "gaming"},
    {"id": 52, "name": "Dell USB-C to HDMI 2.0 Adapter",         "description": "Compact adapter for connecting USB-C laptops to HDMI displays at up to 4K 60Hz resolution.",                                                             "price": 29.99,    "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "consumer"},
    {"id": 53, "name": "Dell 65W USB-C Power Bank",               "description": "65W USB-C power bank that charges laptops, tablets, and phones, with a compact design for travel.",                                                     "price": 89.99,    "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "consumer"},
    {"id": 54, "name": "Dell Active Stylus PN7522W",              "description": "Precision active stylus with 4096 levels of pressure sensitivity and tilt support for natural writing and drawing on 2-in-1 laptops.",                  "price": 49.99,    "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "consumer"},
    {"id": 55, "name": "Dell Pro Stereo Headset UC350",           "description": "Wired stereo headset certified for Microsoft Teams and Skype for Business, with in-line call controls and noise-cancelling microphone.",                 "price": 49.99,    "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "business"},
    # --- Enterprise networking / storage ---
    {"id": 56, "name": "Dell Networking Switch N1124P",           "description": "24-port PoE+ managed switch for small to medium businesses, with four SFP uplinks and simplified cloud management.",                                     "price": 699.99,   "category_code": "electronics.networking",   "brand": "dell",       "product_category": "enterprise"},
    {"id": 57, "name": "Dell PowerVault ME5024 Storage Array",    "description": "All-flash or hybrid storage array for entry-level SAN environments, with dual active controllers and NVMe drive support.",                               "price": 3499.99,  "category_code": "electronics.storage",      "brand": "dell",       "product_category": "enterprise"},
    {"id": 58, "name": "Dell EMC PowerStore 500T",                "description": "Midrange all-flash storage appliance with intelligent automation, inline data reduction, and seamless cloud integration.",                               "price": 2499.99,  "category_code": "electronics.storage",      "brand": "dell",       "product_category": "enterprise"},
    # --- Bags ---
    {"id": 59, "name": "Dell Pro Backpack 15",                    "description": "Padded 15-inch laptop backpack with multiple compartments, water-resistant base, and comfortable ergonomic straps.",                                    "price": 69.99,    "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "consumer"},
    {"id": 60, "name": "Dell Premier Briefcase 15",               "description": "Professional 15-inch briefcase made from premium materials, with a dedicated laptop sleeve and business card holder.",                                    "price": 79.99,    "category_code": "electronics.accessories",  "brand": "dell",       "product_category": "business"},
    {"id": 61, "name": "Alienware Vindicator 2.0 Backpack",       "description": "Gaming backpack with dedicated 17-inch laptop compartment, cable management channels, and Alienware-branded design.",                                   "price": 89.99,    "category_code": "electronics.accessories",  "brand": "alienware",  "product_category": "gaming"},
    # --- More monitors ---
    {"id": 62, "name": "Dell 32 4K USB-C Hub Monitor",           "description": "32-inch 4K monitor with built-in USB-C hub, Thunderbolt 4 passthrough, and RJ45 Ethernet for single-cable docking.",                                    "price": 649.99,   "category_code": "electronics.monitor",      "brand": "dell",       "product_category": "business"},
    {"id": 63, "name": "Dell 40 Curved Video Conferencing Monitor", "description": "40-inch curved WUHD monitor with built-in 5MP webcam, speaker bar, and noise-cancelling microphone for immersive collaboration.",                   "price": 1499.99,  "category_code": "electronics.monitor",      "brand": "dell",       "product_category": "enterprise"},
    {"id": 64, "name": "Dell 24 USB-C Hub Monitor",              "description": "24-inch QHD monitor with USB-C hub, 65W charging, and height-adjustable stand for an organised, cable-free workspace.",                                  "price": 349.99,   "category_code": "electronics.monitor",      "brand": "dell",       "product_category": "business"},
]

# Persona archetypes bias both category_code and product_category to produce distinct clusters.
# Each archetype is kept intentionally distinct to avoid collapsing into the same cluster:
#   - gamer:      Alienware brand, gaming products, high-end monitors
#   - business:   Dell brand, monitors + accessories + docking stations (office peripherals)
#   - enterprise: Dell brand, servers + workstations + networking + storage (IT buyers)
#   - consumer:   Dell brand, cheap laptops + desktops only (no monitors, no accessories)
ARCHETYPES = {
    "gamer":      {"brands": ["alienware"], "categories": ["electronics.desktop", "electronics.monitor", "electronics.laptop", "electronics.accessories"], "product_categories": ["gaming"],      "weight": 0.25},
    "business":   {"brands": ["dell"],      "categories": ["electronics.monitor", "electronics.accessories"],                                               "product_categories": ["business"],    "weight": 0.25},
    "enterprise": {"brands": ["dell"],      "categories": ["electronics.workstation", "electronics.server", "electronics.networking", "electronics.storage"], "product_categories": ["enterprise"], "weight": 0.25},
    "consumer":   {"brands": ["dell"],      "categories": ["electronics.laptop", "electronics.desktop"],                                                    "product_categories": ["consumer"],    "weight": 0.25},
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
    if random.random() < 0.85:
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
        cookies = {
            "user_session": f"{event.get('user_id', '')}:{event.get('user_session', '')}",
        }
        response = requests.post(url, json=event, cookies=cookies, timeout=5)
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
