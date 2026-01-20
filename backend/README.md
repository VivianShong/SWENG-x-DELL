# User Context Engine

A real-time user context tracking and decision engine that processes browser events to build intelligent user profiles and detect behavioral signals.

## Architecture

```
┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│   Browser    │────────▶│  FastAPI     │────────▶│   Redpanda   │
│  (Events)    │  HTTP   │     API      │  Kafka  │   (Queue)    │
└──────────────┘         └──────────────┘         └──────────────┘
                                                           │
                                                           ▼
                         ┌──────────────┐         ┌──────────────┐
                         │    Redis     │◀────────│  Ingestion   │
                         │  (Storage)   │         │   Service    │
                         └──────────────┘         └──────────────┘
                                │
                                ▼
                         ┌──────────────┐
                         │  API Reads   │
                         │   Context    │
                         └──────────────┘
```

### Components

1. **API Service** (FastAPI)
   - Receives events from browsers/clients via HTTP
   - Publishes events to Kafka topic
   - Serves user context data on demand
   - Health checks and monitoring

2. **Ingestion Service** (Kafka Consumer)
   - Consumes events from Kafka
   - Processes events through Context Engine
   - Updates Redis with user context
   - Runs decision logic for intent classification

3. **Context Engine** (Core Logic)
   - Analyzes behavioral signals
   - Classifies user intent (frustrated, high-intent, browsing, etc.)
   - Detects patterns (rage clicks, cart abandonment, price comparing)
   - Sets actionable flags for interventions

4. **Infrastructure**
   - **Redis**: Fast user context storage
   - **Redpanda**: Kafka-compatible event streaming
   - **Docker**: Containerized deployment

## Project Structure

```
backend/
├── docker-compose.yml       # Orchestrates all services
├── requirements.txt         # Python dependencies
├── .env                     # Environment configuration
│
├── api/                     # FastAPI Web Server
│   ├── Dockerfile
│   ├── main.py              # FastAPI routes
│   ├── schemas.py           # Request/response models
│   ├── service.py           # Business logic
│   └── dependencies.py      # Dependency injection
│
├── ingestion/               # Event Stream Processor
│   ├── Dockerfile
│   ├── consumer.py          # Kafka consumer loop
│   ├── processor.py         # Event orchestration
│   ├── context_engine.py    # Core decision logic
│   └── models.py            # Domain models
│
├── common/                  # Shared utilities
│   ├── config.py            # Configuration management
│   ├── redis_client.py      # Redis wrapper
│   ├── kafka_client.py      # Kafka producer/consumer
│   └── logger.py            # Structured logging
│
└── tests/
    ├── mock_events.py       # Mock event generator
    └── test_api.py          # API tests
```

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)

### 1. Start Infrastructure & Services

```bash
cd backend
docker-compose up -d
```

This starts:
- Redis on `localhost:6379`
- Redpanda on `localhost:19092`
- API on `http://localhost:8000`
- Ingestion service (background)

### 2. Verify Services

Check health:
```bash
curl http://localhost:8000/health
```

View API docs:
```
http://localhost:8000/docs
```

### 3. Send Test Events

Generate mock traffic:
```bash
# Install dependencies first
pip install -r requirements.txt

# Run mock event generator
python tests/mock_events.py
```

Edit `DRY_RUN = False` in [mock_events.py](tests/mock_events.py) to actually send events.

### 4. Query User Context

```bash
# Get context for a user
curl http://localhost:8000/context/u_1234

# Get session events
curl http://localhost:8000/session/sess_abc123/events
```

## Local Development (Without Docker)

### 1. Start Infrastructure Only

```bash
# Start only Redis and Redpanda
docker-compose up redis redpanda -d
```

### 2. Configure for Local

```bash
cp .env.local .env
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run Services Manually

Terminal 1 - API:
```bash
python -m uvicorn api.main:app --reload
```

Terminal 2 - Ingestion:
```bash
python ingestion/consumer.py
```

Terminal 3 - Mock Events:
```bash
python tests/mock_events.py
```

## Event Types Supported

| Event Type | Description | Key Properties |
|------------|-------------|----------------|
| `page_view` | User views a page | `url`, `referrer` |
| `search_query` | Search performed | `query` |
| `filter_applied` | Filter/sort applied | `filter_type`, `value` |
| `view_product` | Product viewed | `product_id`, `name`, `price` |
| `read_reviews` | User reads reviews | `product_id` |
| `add_to_cart` | Item added to cart | `product_id`, `quantity` |
| `remove_from_cart` | Item removed | `product_id` |
| `checkout_start` | Checkout initiated | `cart_total` |
| `purchase_completed` | Order completed | `order_id`, `total` |
| `error_viewed` | Error encountered | `error_message` |
| `rage_click` | Frustrated clicking | `clicks_per_second`, `element_id` |
| `copy_text` | Text copied (price comparing) | `text_copied` |

## Intent Classification

The Context Engine classifies users into these intent categories:

- **`high_purchase_intent`**: Viewed 3+ products, items in cart
- **`frustrated`**: Rage clicks or multiple errors
- **`abandoned_cart`**: Items in cart but no recent activity
- **`price_comparing`**: Copying text, multiple searches
- **`researching`**: Reading reviews
- **`browsing`**: Viewing products casually
- **`unknown`**: Not enough data

## Decision Flags

Three boolean flags trigger interventions:

```python
is_frustrated       # Show support chat, apologize
has_high_intent     # Offer limited-time discount
likely_to_convert   # Gentle reminder about cart
```

## Configuration

Edit [.env](backend/.env) to customize:

```bash
# Redis
REDIS_HOST=redis
REDIS_PORT=6379

# Kafka/Redpanda
KAFKA_BOOTSTRAP_SERVERS=redpanda:9092
KAFKA_TOPIC_EVENTS=user-events

# Thresholds
RAGE_CLICK_THRESHOLD=5          # clicks/second
CART_ABANDON_TIMEOUT=300        # seconds
HIGH_INTENT_VIEW_COUNT=3        # product views

# Logging
LOG_LEVEL=INFO
```

## API Endpoints

### Events

- `POST /event` - Submit browser event
  - Returns `202 Accepted` immediately
  - Event queued to Kafka for async processing

### Context Retrieval

- `GET /context/{user_id}` - Get user context
  - Returns full context with intent and flags

- `GET /session/{session_id}/events` - Get session event history
  - Returns all events for debugging

### Monitoring

- `GET /health` - Health check
  - Checks Redis and Kafka connectivity

- `GET /` - API info

## Testing

Run API tests:
```bash
pytest tests/test_api.py -v
```

## Example Usage

### Send Event
```python
import requests

event = {
    "event_id": "evt_123",
    "user_id": "u_5678",
    "session_id": "sess_abc",
    "event_type": "view_product",
    "timestamp": "2024-01-20T10:30:00Z",
    "device": "mobile",
    "properties": {
        "product_id": "p_101",
        "name": "Nike Shoes",
        "price": 120.00
    }
}

response = requests.post("http://localhost:8000/event", json=event)
print(response.json())
```

### Get Context
```python
import requests

context = requests.get("http://localhost:8000/context/u_5678").json()

if context["is_frustrated"]:
    print("User needs help!")
elif context["has_high_intent"]:
    print("Offer discount!")
elif context["likely_to_convert"]:
    print("Send cart reminder!")
```

## Monitoring Logs

View all logs:
```bash
docker-compose logs -f
```

View specific service:
```bash
docker-compose logs -f api
docker-compose logs -f ingestion
```

## Stopping Services

```bash
docker-compose down
```

Remove volumes (clears data):
```bash
docker-compose down -v
```

## Troubleshooting

### API can't connect to Redis
- Check if Redis container is running: `docker ps`
- Verify Redis health: `docker-compose ps`
- Check logs: `docker-compose logs redis`

### Ingestion service not processing events
- Check Redpanda health: `docker-compose logs redpanda`
- Verify topic exists: `docker exec -it context-engine-redpanda rpk topic list`
- Check consumer logs: `docker-compose logs ingestion`

### Events not appearing in Redis
- Ensure ingestion service is running
- Check for errors in logs
- Verify event format matches schema

## Next Steps

1. **Add more event types** - Extend [models.py](ingestion/models.py)
2. **Custom decision logic** - Modify [context_engine.py](ingestion/context_engine.py)
3. **Real-time notifications** - Add WebSocket endpoint in API
4. **Machine learning** - Train models on behavioral patterns
5. **A/B testing** - Store experiment cohorts in context

## License

MIT
