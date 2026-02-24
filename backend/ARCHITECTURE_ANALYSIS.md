# Architecture Analysis: User Context Engine

_Last updated: 2026-02-23_

---

## Current Architecture

### Service Map

```
Browser / mock-data generator
        │
        │  POST /events
        ▼
┌─────────────────┐
│     ingest      │  FastAPI on port 8010
│  (ingest/main)  │  – validates events (Pydantic)
│                 │  – publishes to Kafka topic "user-events"
│                 │  – reads Redis for GET /sessions, /summary, /personas
└────────┬────────┘
         │ Kafka: user-events
         ├──────────────────────────────┐
         ▼                              ▼
┌─────────────────┐            ┌─────────────────┐
│     engine      │            │     reducer     │
│ (engine/main)   │            │ (reducer/main)  │
│                 │            │                 │
│ – rules engine  │            │ – tracks clicks,│
│ – writes Redis  │            │   hovers,search │
│   personas+stats│            │ – IN-MEMORY ONLY│
└────────┬────────┘            └─────────────────┘
         │
         ▼
┌─────────────────┐
│      Redis      │
│  user:{session} │
│  { personas,    │
│    stats,       │
│    user_id,     │
│    last_updated }│
└─────────────────┘
         │
         │ hgetall / keys scan
         ▼
   ingest API serves
   dashboard queries
```

---

## Issues Found

### 1. Reducer Is Orphaned

**File:** [reducer/main.py](reducer/main.py)

The reducer consumes the same `user-events` Kafka topic as the engine, but:
- Stores everything **in-memory only** (`sessions = {}`) — no Redis write, no persistence
- Tracks `click`, `hover`, `search` event types, but the actual events emitted are `view`, `button_press`, `cart`, `buy` — the counters (`total_clicks`, `total_hovers`, `total_searches`) will always be 0
- Its output is never read by anything — no API endpoint exposes reducer state
- It duplicates the engine's job (session tracking)

**Recommendation:** Either wire the reducer to write to Redis (with a different key namespace, e.g. `session:{id}`) and expose it via the API, or remove it. Right now it consumes CPU and Kafka offsets for no effect.

---

### 2. Engine Uses In-Memory Event Storage for Persona Identification

**File:** [engine/rules_engine.py](engine/rules_engine.py)

```python
# All events stored in memory
self.user_events: Dict[str, List[Dict]] = defaultdict(list)

# Every new event triggers full re-scan of all past events
def identify_personas(self, user_session):
    events = self.get_user_events(user_session)  # fetch ALL events
    for rule in self.rules:
        rule.evaluate(events)                     # scan ALL events per rule
```

Problems:
- **O(n²) complexity** — event 100 triggers 100-event scan × 3 rules
- **Lost on restart** — engine restarts clear all persona state
- **Not horizontally scalable** — two engine instances have split views of sessions
- **Redundant** — the stats already stored in Redis contain everything the rules need

The engine already writes the right counters to Redis (`brand_distribution`, `high_value_products_viewed`). The rules should read from those stats instead of re-scanning memory.

**Recommendation:** See migration path below.

---

### 3. Two Consumers on the Same Topic, Same Group Conflict Risk

**File:** [docker-compose.yml](docker-compose.yml)

Both engine and reducer consume `user-events`. The reducer has no `group_id` set, so Kafka assigns a random one. The engine uses `group_id="rules-engine-group"`. This means:
- Each event is processed by both services (correct, since different groups)
- But the reducer's random group causes it to always re-read from the start on restart (`auto_offset_reset="latest"` mitigates this but wastes Kafka partition assignments)

**Recommendation:** Give the reducer an explicit `group_id` (e.g. `"reducer-group"`) so offset tracking is stable.

---

### 4. Dashboard Endpoints Have No Auth (Merge Conflict Regression)

**File:** [ingest/main.py](ingest/main.py)

The `GET /sessions` and `GET /summary/{session}` endpoints are currently **unauthenticated** — the API key auth (`X-API-Key` / `DASHBOARD_API_KEY`) was added in a previous session but was lost in a merge conflict. This means anyone with network access to port 8010 can enumerate all user sessions and their full behavioural profiles.

**Recommendation:** Re-apply `Security(require_dashboard_key)` dependency to `/sessions` and `/summary/{session}`.

---

### 5. Redis Key Scan Is Not Production-Safe

**File:** [ingest/main.py:207](ingest/main.py)

```python
session_keys = redis_client.keys("user:*")
```

`KEYS` is a blocking O(N) command that locks Redis while it scans. With thousands of sessions this will stall every other Redis operation.

**Recommendation:** Replace with `SCAN` (cursor-based, non-blocking):
```python
session_keys = []
cursor = 0
while True:
    cursor, keys = redis_client.scan(cursor, match="user:*", count=100)
    session_keys.extend(keys)
    if cursor == 0:
        break
```

---

### 6. `product_id` Type Inconsistency

**File:** [frontend/public/tracker.js:157](../frontend/public/tracker.js) vs [ingest/main.py](ingest/main.py)

The tracker sends `product_id` as a string from `urlParams.get("id")` (cart/buy events), but the Pydantic schema expects `Optional[int]`. This will cause a validation error for cart and buy events triggered from the product page. The mock generator sends it correctly as `int`, masking this bug.

**Recommendation:** In the tracker, parse `product_id` before sending: `product_id: parseInt(productId)`.

---

### 7. Ingest Crashes If Kafka Is Unavailable at Startup

**File:** [ingest/main.py:47](ingest/main.py)

```python
producer = KafkaProducer(
    bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVER"),
    ...
)
```

This runs at module import time with no retry logic. If Kafka hasn't finished starting, the ingest container crashes immediately and never recovers. The engine has retry logic (5 attempts); ingest does not.

**Recommendation:** Wrap the `KafkaProducer` instantiation in retry logic matching the engine's pattern, or use a lazy-init approach (connect on first event, not at startup).

---

### 8. `GamerRule` Requires Raw Event Text — Cannot Use Stats

**File:** [engine/rules_engine.py:55](engine/rules_engine.py)

```python
# Looks inside product description text
"gaming" in event.get("product_details", {}).get("description", "").lower()
```

This is the one rule that genuinely requires raw event data (text matching), meaning it cannot be converted to stats-based evaluation without first adding a `gaming_product_count` counter to the stats written by the engine.

**Recommendation:** Add `gaming_product_count` to the stats written in `update_user_stats_in_redis` so all three rules can eventually be evaluated from stats alone.

---

## Priority Improvements

| # | Issue | Effort | Impact |
|---|-------|--------|--------|
| 1 | Re-apply API key auth to dashboard endpoints | Low | High (security) |
| 2 | Fix `product_id` string→int in tracker.js | Low | High (data correctness) |
| 3 | Replace `KEYS` with `SCAN` in `/sessions` | Low | High (production safety) |
| 4 | Add Kafka retry to ingest startup | Low | Medium (reliability) |
| 5 | Add `gaming_product_count` to engine stats | Low | Medium (enables stats migration) |
| 6 | Migrate rules engine to Redis-stats evaluation | Medium | High (scalability + persistence) |
| 7 | Fix reducer event type mismatch or remove it | Medium | Medium (correctness) |

---

## Recommended Migration: Rules Engine → Redis-Stats

Once `gaming_product_count` is tracked in stats (issue #5), all three rules can be evaluated from Redis without keeping events in memory:

```python
# engine/rules_engine.py — future stats-based evaluation
def identify_personas_from_stats(stats: dict) -> set:
    personas = set()
    total = stats.get("total_events", 0)
    if total == 0:
        return personas

    dell_count = stats.get("brand_distribution", {}).get("dell", 0)
    if dell_count / total >= 0.8:
        personas.add("dell loyal customer")

    if stats.get("high_value_products_viewed", 0) >= 5:
        personas.add("high value customer")

    if stats.get("gaming_product_count", 0) >= 5:
        personas.add("gamer")

    return personas
```

This eliminates the in-memory `user_events` dict entirely, making the engine stateless, restartable, and horizontally scalable.

---

## What Is Working Well

- **Clean Kafka pipeline** — ingest → Kafka → engine separation is correct
- **Incremental Redis stats** — engine writes stats per-event, not as a batch
- **Pydantic validation** — ingest rejects malformed events before they enter Kafka
- **Docker Compose profiles** — mock data generator correctly isolated with `profiles: [mock]`
- **CORS configured** — frontend can call the ingest API from any origin (fine for dev)
