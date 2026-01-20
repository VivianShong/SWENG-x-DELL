# Quick Start Guide

## Start the System

```bash
cd backend
docker-compose up -d
```

Wait 30 seconds for services to be healthy, then verify:

```bash
curl http://localhost:8000/health
```

## Send Events

### Using curl

```bash
curl -X POST http://localhost:8000/event \
  -H "Content-Type: application/json" \
  -d '{
    "event_id": "evt_123",
    "user_id": "user_456",
    "session_id": "sess_789",
    "event_type": "view_product",
    "timestamp": "2024-01-20T10:30:00Z",
    "device": "mobile",
    "properties": {
      "product_id": "p_101",
      "name": "Nike Shoes",
      "price": 120.00
    }
  }'
```

### Using Python

```python
import requests

event = {
    "event_id": "evt_123",
    "user_id": "user_456",
    "session_id": "sess_789",
    "event_type": "add_to_cart",
    "timestamp": "2024-01-20T10:30:00Z",
    "device": "desktop",
    "properties": {
        "product_id": "p_101",
        "quantity": 1
    }
}

response = requests.post("http://localhost:8000/event", json=event)
print(response.json())
```

## Get User Context

```bash
# Replace user_456 with your user ID
curl http://localhost:8000/context/user_456 | python -m json.tool
```

Response:
```json
{
  "user_id": "user_456",
  "total_events": 10,
  "product_views": ["p_101", "p_102"],
  "cart_items": ["p_101"],
  "current_intent": "high_purchase_intent",
  "is_frustrated": false,
  "has_high_intent": true,
  "likely_to_convert": true
}
```

## Get Session Events

```bash
curl http://localhost:8000/session/sess_789/events | python -m json.tool
```

## Run Tests

```bash
# End-to-end test
python tests/test_e2e.py

# Frustrated user test
python tests/test_frustrated_user.py

# Generate continuous mock traffic
python tests/mock_events.py  # Edit DRY_RUN=False to send
```

## View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f api
docker-compose logs -f ingestion

# Filter for warnings
docker-compose logs ingestion | grep WARNING
```

## Interactive API Documentation

Open in browser: http://localhost:8000/docs

## Stop Services

```bash
docker-compose down

# Remove data volumes
docker-compose down -v
```

## Common Event Types

| Event | Purpose |
|-------|---------|
| `page_view` | User views a page |
| `search_query` | User searches |
| `view_product` | User views product |
| `add_to_cart` | User adds to cart |
| `checkout_start` | User starts checkout |
| `purchase_completed` | User completes purchase |
| `error_viewed` | User encounters error |
| `rage_click` | User frantically clicks |

## Decision Flags

Check these in your frontend to trigger actions:

```javascript
const context = await fetch(`/context/${userId}`).then(r => r.json());

if (context.is_frustrated) {
  // Show support chat
  openSupportChat();
}

if (context.has_high_intent) {
  // Show limited-time discount
  showDiscountOffer();
}

if (context.likely_to_convert) {
  // Send cart reminder
  showCartReminder();
}
```

## Troubleshooting

**Events not processing?**
- Check ingestion logs: `docker-compose logs ingestion`
- Verify Kafka is healthy: `docker-compose ps`

**Context not found?**
- Wait 2-3 seconds after sending events
- Check Redis: `docker exec -it context-engine-redis redis-cli`
- Run: `KEYS user:*`

**Services won't start?**
- Check ports are free: `lsof -i :8000,6379,9092`
- Remove old containers: `docker-compose down -v`
- Rebuild: `docker-compose up -d --build`
