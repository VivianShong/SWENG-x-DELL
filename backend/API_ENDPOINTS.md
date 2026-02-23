# API Endpoints - User Context Engine

Base URL: `http://localhost:8010`

## Endpoints

### 1. POST /events
**Ingest user events from the frontend.**

**Request:**
```bash
curl -X POST http://localhost:8010/events \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "view",
    "user_id": 12345,
    "user_session": "abc123",
    "event_time": "2026-02-16T10:00:00.000Z",
    "product_id": 1,
    "brand": "alienware",
    "price": 2199.99,
    "category_code": "electronics.desktop",
    "product_details": {
      "name": "Gaming Desktop",
      "description": "High-performance gaming desktop"
    }
  }'
```

**Response:**
```json
{"status": "ok"}
```

---

### 2. GET /personas/{user_session}
**Get identified personas for a user session.**

**Request:**
```bash
curl http://localhost:8010/personas/abc123
```

**Response (personas found):**
```json
{
  "user_session": "abc123",
  "personas": ["gamer", "high value customer"],
  "count": 2
}
```

**Response (no personas yet):**
```json
{
  "user_session": "abc123",
  "personas": [],
  "count": 0,
  "message": "No personas identified yet or session not found"
}
```

---

### 3. GET /summary/{user_session}
**Get full user summary including personas and detailed statistics.**

**Request:**
```bash
curl http://localhost:8010/summary/abc123
```

**Response (found):**
```json
{
  "user_session": "abc123",
  "user_id": 12345,
  "personas": ["gamer", "high value customer"],
  "total_personas": 2,
  "statistics": {
    "total_events": 8,
    "brand_distribution": {
      "dell": 4,
      "alienware": 3,
      "hp": 1
    },
    "category_distribution": {
      "electronics.laptop": 3,
      "electronics.monitor": 1,
      "electronics.desktop": 3,
      "electronics.keyboard": 1
    },
    "total_product_value_viewed": 11679.92,
    "high_value_products_viewed": 3,
    "average_product_price": 1459.99
  },
  "last_updated": 1771255811.14,
  "cache_latency_ms": 0.56
}
```

**Response (not found):**
```json
{
  "detail": "Session 'abc123' not found or no personas identified yet"
}
```
*HTTP Status: 404*

---

### 4. GET /sessions
**List all active user sessions with their summaries.**

**Request:**
```bash
curl http://localhost:8010/sessions
```

**Response:**
```json
{
  "users": [
    {
      "user_id": 12345,
      "total_sessions": 2,
      "sessions": [
        {
          "user_session": "abc123",
          "user_id": 12345,
          "personas": ["gamer", "high value customer"],
          "total_personas": 2,
          "statistics": {
            "total_events": 8,
            "brand_distribution": { "alienware": 5, "dell": 3 },
            "category_distribution": { "electronics.desktop": 5, "electronics.laptop": 3 },
            "total_product_value_viewed": 11679.92,
            "high_value_products_viewed": 3,
            "average_product_price": 1459.99
          },
          "last_updated": 1771255811.14
        }
      ]
    }
  ],
  "total_users": 1,
  "total_sessions": 2,
  "cache_latency_ms": 1.23
}
```

---

### 5. GET /health
**Health check endpoint.**

**Request:**
```bash
curl http://localhost:8010/health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "ingestion",
  "redis": "connected",
  "kafka": "connected"
}
```

---

## Persona Types

The rules engine can identify the following personas:

| Persona | Criteria |
|---------|----------|
| **Dell Loyal Customer** | 80%+ of clicks on Dell products |
| **High Value Customer** | 5+ clicks on items >€2000 |
| **Gamer** | 5+ clicks on products with "gaming" in description |

---

## Usage Examples

### Track a user session and check personas

```bash
SESSION="test-$(date +%s)"

# Send 5 gaming events
for i in {1..5}; do
  curl -s -X POST http://localhost:8010/events \
    -H "Content-Type: application/json" \
    -d "{
      \"event_type\": \"view\",
      \"user_id\": 12345,
      \"user_session\": \"$SESSION\",
      \"event_time\": \"$(date -u +%Y-%m-%dT%H:%M:%S.000Z)\",
      \"product_id\": $i,
      \"brand\": \"alienware\",
      \"price\": 2299.99,
      \"category_code\": \"electronics.desktop\",
      \"product_details\": {
        \"name\": \"Gaming Product $i\",
        \"description\": \"High-performance gaming desktop\"
      }
    }" > /dev/null
  sleep 0.5
done

# Wait for processing
sleep 3

# Check personas
curl http://localhost:8010/personas/$SESSION | python3 -m json.tool
```

Expected output:
```json
{
  "user_session": "test-1234567890",
  "personas": ["gamer", "high value customer"],
  "count": 2
}
```

---

## Error Responses

### 404 Not Found
Session doesn't exist or no personas identified yet.

### 500 Internal Server Error
Redis or internal error.

### 503 Service Unavailable
Redis connection not available.

---

## Integration with Frontend

The frontend tracker (`frontend/public/tracker.js`) automatically sends events to `POST /events` when users interact with products.

To display personas in the frontend:
```javascript
async function getUserPersonas(sessionId) {
  const response = await fetch(`http://localhost:8010/personas/${sessionId}`);
  const data = await response.json();
  return data.personas;
}
```

---

## CORS

The API has CORS enabled for all origins (`allow_origins=["*"]`), so it can be called from any frontend domain.
