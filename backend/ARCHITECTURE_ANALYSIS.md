# Architecture Analysis: Persona Identification

## Current Approach Evaluation

### How It Works Now

**NO, the engine is NOT using Redis stats for persona identification.**

The current flow:

```
1. Event arrives → Engine
2. Store event in MEMORY (rules_engine.user_events dict)
3. Get ALL events from MEMORY
4. Evaluate rules against ALL memory events (O(n) per event)
5. Identify personas
6. Update stats in REDIS (incremental)
7. Store personas in REDIS
```

### Data Flow Diagram

```
Event → [Add to Memory] → [Get ALL from Memory] → [Evaluate Rules] → Personas
                ↓                                        ↓
         In-Memory Dict                             Redis Stats
         (user_events)                           (incremental update)
```

### The Problem: Split Brain Architecture

We have **TWO sources of truth**:

| Data | Storage | Purpose | Persistence |
|------|---------|---------|-------------|
| **Events** | Memory | Persona identification | ❌ Lost on restart |
| **Stats** | Redis | API exposure | ✅ Persists |

### Issues with Current Approach

#### 1. **Data Duplication**
```python
# Memory storage
rules_engine.user_events[session] = [event1, event2, ...]

# Redis storage (stats only)
redis.hset(f"user:{session}", "stats", json.dumps({
    "total_events": 2,
    "brand_distribution": {"dell": 2}
}))
```

**Same information, stored twice, different formats!**

#### 2. **Inconsistency on Restart**

```python
# Before restart:
- Memory: [100 events for session ABC]
- Redis: {"total_events": 100, "brand_distribution": {...}}

# After engine restart:
- Memory: [] (empty!)
- Redis: {"total_events": 100, ...} (still there)

# Result: Persona identification breaks (no events in memory)
# But stats API still works (reads from Redis)
```

#### 3. **Not Scalable - No Horizontal Scaling**

```
Engine Instance 1: Has events for sessions A, B in memory
Engine Instance 2: Has events for sessions C, D in memory

Problem: Can't route requests to either instance
Solution: Need shared state (Redis)
```

#### 4. **Inefficient Re-evaluation**

Every single event triggers full re-evaluation:

```python
# Event 1 arrives → Evaluate 1 event against all rules
# Event 2 arrives → Evaluate 2 events against all rules
# Event 3 arrives → Evaluate 3 events against all rules
# ...
# Event 100 arrives → Evaluate 100 events against all rules

# Total evaluations: 1 + 2 + 3 + ... + 100 = 5,050 evaluations!
# For n events: O(n²) complexity
```

#### 5. **Rules Look at Raw Events, Not Stats**

```python
class DellLoyalCustomerRule:
    def evaluate(self, events: List[Dict]) -> bool:
        # Loops through ALL events
        dell_count = sum(1 for e in events if e.get("brand") == "dell")
        percentage = (dell_count / len(events)) * 100
        return percentage >= 80
```

**But we already have this in Redis!**
```json
{
  "brand_distribution": {"dell": 8, "alienware": 2},
  "total_events": 10
}
```

Could just do: `stats["brand_distribution"]["dell"] / stats["total_events"] >= 0.8`

---

## Better Approach (Future Configuration)

### Option 1: Redis-Based Persona Identification ⭐ Recommended

**Use Redis stats for persona identification instead of memory events.**

```python
def identify_personas_from_stats(stats: dict) -> set:
    personas = set()

    # Dell Loyal Customer (80%+ Dell)
    total = stats["total_events"]
    dell_count = stats["brand_distribution"].get("dell", 0)
    if total > 0 and (dell_count / total) >= 0.8:
        personas.add("dell loyal customer")

    # High Value Customer (5+ items >€2000)
    if stats["high_value_products_viewed"] >= 5:
        personas.add("high value customer")

    # Gamer (5+ gaming products) - requires event data
    # Would need to track "gaming_product_count" in stats

    return personas
```

**Pros:**
- ✅ Stateless (no memory storage)
- ✅ Survives restarts
- ✅ Horizontally scalable
- ✅ O(1) complexity
- ✅ Single source of truth (Redis)

**Cons:**
- ❌ Some rules need raw event data (e.g., "gaming" in description)
- ❌ Requires storing more counters in stats

### Option 2: Hybrid Approach

**Use stats where possible, fall back to events for complex rules.**

```python
def identify_personas_hybrid(user_session: str) -> set:
    # Get stats from Redis (O(1))
    stats = redis.hget(f"user:{user_session}", "stats")
    personas = set()

    # Simple rules use stats
    if stats["total_events"] > 0:
        dell_pct = stats["brand_distribution"].get("dell", 0) / stats["total_events"]
        if dell_pct >= 0.8:
            personas.add("dell loyal customer")

    if stats["high_value_products_viewed"] >= 5:
        personas.add("high value customer")

    # Complex rules use event data
    if stats.get("gaming_product_count", 0) >= 5:
        personas.add("gamer")

    return personas
```

**Pros:**
- ✅ Best of both worlds
- ✅ Most efficient
- ✅ Stateless

### Option 3: Event Sourcing with Redis Streams

**Store events in Redis Streams instead of memory.**

```python
# Store event
redis.xadd(f"events:{user_session}", {"event": json.dumps(event)})

# Read events
events = redis.xrange(f"events:{user_session}")

# Evaluate
personas = evaluate_rules(events)
```

**Pros:**
- ✅ Persisted events
- ✅ Audit trail
- ✅ Can replay

**Cons:**
- ❌ Still O(n) evaluation
- ❌ More Redis memory usage

---

## Comparison Table

| Approach | Complexity | Stateless | Scalable | Persists | Memory Usage |
|----------|-----------|-----------|----------|----------|--------------|
| **Current (Memory)** | O(n²) | ❌ | ❌ | ❌ | High |
| **Redis Stats** | O(1) | ✅ | ✅ | ✅ | Low |
| **Hybrid** | O(1) | ✅ | ✅ | ✅ | Low |
| **Event Sourcing** | O(n) | ✅ | ✅ | ✅ | Very High |

---

## Recommended Future Configuration

### Configuration Options

```python
# config.py or environment variables

PERSONA_EVAL_MODE = "stats"  # "memory", "stats", "hybrid", "event_stream"

# Stats-based configuration
STATS_BASED_RULES = {
    "dell_loyal_customer": {
        "enabled": True,
        "stat_key": "brand_distribution.dell",
        "threshold": 0.8
    },
    "high_value_customer": {
        "enabled": True,
        "stat_key": "high_value_products_viewed",
        "threshold": 5
    },
    "gamer": {
        "enabled": True,
        "stat_key": "gaming_product_count",  # Need to track this
        "threshold": 5
    }
}

# Optimization
CACHE_PERSONA_RESULTS = True
REEVALUATE_EVERY_N_EVENTS = 5  # Only re-evaluate every 5 events
```

### Implementation Sketch

```python
class ConfigurableRulesEngine:
    def __init__(self, mode="stats"):
        self.mode = mode
        self.persona_cache = {}

    def identify_personas(self, user_session: str) -> set:
        if self.mode == "memory":
            return self._identify_from_memory(user_session)
        elif self.mode == "stats":
            return self._identify_from_stats(user_session)
        elif self.mode == "hybrid":
            return self._identify_hybrid(user_session)

    def _identify_from_stats(self, user_session: str) -> set:
        stats = self._get_stats_from_redis(user_session)
        personas = set()

        for rule_name, config in STATS_BASED_RULES.items():
            if not config["enabled"]:
                continue

            value = self._get_nested_stat(stats, config["stat_key"])
            if value >= config["threshold"]:
                personas.add(rule_name)

        return personas
```

---

## Migration Path

### Phase 1: Track Additional Stats (Now)
Add counters for all persona rules:
```json
{
  "gaming_product_count": 5,
  "luxury_brand_count": 3,
  "mobile_device_count": 2
}
```

### Phase 2: Implement Stats-Based Evaluation (Next)
Refactor rules to use stats instead of raw events.

### Phase 3: Add Configuration (Future)
Allow switching between modes via config.

### Phase 4: Remove Memory Storage (Later)
Once stats-based approach is validated.

---

## Performance Impact

### Current (Memory-Based)
- Per event: O(n) evaluation where n = events
- Memory: ~1KB per event × number of sessions
- Restart: Data loss

### Future (Stats-Based)
- Per event: O(1) stats lookup + increment
- Memory: ~100 bytes per session (just counters)
- Restart: No data loss

### Expected Improvement
- **100x faster** persona identification
- **10x less memory** usage
- **Infinite scalability** (stateless)

---

## Recommendation

**Implement Option 1 (Redis-Based) with configuration**

1. Add counters for all persona criteria to stats
2. Implement stats-based persona evaluation
3. Add `PERSONA_EVAL_MODE` configuration
4. Keep memory-based as fallback initially
5. Deprecate memory-based after validation

This gives you:
- ✅ Better performance
- ✅ Horizontal scalability
- ✅ Persistence
- ✅ Configurability
- ✅ Backward compatibility during migration
