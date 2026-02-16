# User Context Engine - Backend

A real-time user context tracking and decision engine that processes browser events to build intelligent user profiles and detect behavioral signals.

## Architecture

```
Frontend Events → Ingestion Service → Kafka → Rules Engine → Redis
                     (Port 8010)              (Consumer)    (Personas)
```

**Components:**
1. **Ingestion Service** (`ingest/main.py`) - FastAPI service that receives events from frontend and forwards to Kafka
2. **Kafka** - Message queue for event streaming
3. **Rules Engine** (`engine/main.py`) - Kafka consumer that processes events and identifies user personas
4. **Redis** - Stores identified user personas by session

## Quick Start

### Prerequisites
- Docker Desktop installed and running
- Python 3.11+ (for local development)

### Start All Services

```bash
cd backend

# Start infrastructure (Kafka + Redis)
docker-compose up -d kafka redis

# Wait 10 seconds for Kafka to initialize

# Start ingestion service
docker-compose up -d ingest

# Start rules engine
docker-compose up -d engine
```

### Verify Services

```bash
# Check all services are running
docker-compose ps

# View logs
docker-compose logs -f ingest   # Ingestion service logs
docker-compose logs -f engine   # Rules engine logs

# Test ingestion endpoint
curl -X POST http://localhost:8010/events \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "view",
    "user_id": 12345,
    "user_session": "test-session",
    "event_time": "2026-02-16T10:00:00.000Z",
    "product_id": 1,
    "brand": "dell",
    "price": 1499.99,
    "product_details": {
      "name": "Test Laptop",
      "description": "Gaming laptop"
    }
  }'
```

### Check Personas in Redis

```bash
# Connect to Redis CLI
docker exec -it redis redis-cli

# (If password set) AUTH yourpassword

# Get personas for a session
HGET user:test-session personas
```

## Development

### Run Individual Services

```bash
# Terminal 1 - Kafka
docker-compose up kafka

# Terminal 2 - Redis
docker-compose up redis

# Terminal 3 - Ingestion
docker-compose up ingest

# Terminal 4 - Engine
docker-compose up engine
```

### Rebuild After Code Changes

```bash
# Rebuild specific service
docker-compose up --build engine

# Rebuild all services
docker-compose up --build
```

### Run Tests

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_rules_engine.py -v
```

## Persona Rules

The rules engine identifies user personas based on behavior:

1. **Dell Loyal Customer** - 80%+ of clicks on Dell products
2. **High Value Customer** - 5+ clicks on items >€2000
3. **Gamer** - 5+ clicks on products with "gaming" in description

## API Endpoints

### POST /events
Ingest user events from the frontend.

**Request body:**

```json
{
  "event_type": "view",
  "user_id": 637798632,
  "user_session": "rwzpzcgkxms",
  "event_time": "2026-02-05T13:36:47.736Z",
  "product_id": 4,
  "brand": "dell",
  "price": 1499.99,
  "category_code": "electronics.laptop",
  "product_details": {
    "name": "Latitude 7440 Business Laptop",
    "description": "Secure and reliable business laptop"
  }
}
```

**Response:**
```json
{"status": "ok"}
```

### GET /personas/{user_session}
Get identified personas for a user session.

**Example:**
```bash
curl http://localhost:8010/personas/rwzpzcgkxms
```

**Response:**
```json
{
  "user_session": "rwzpzcgkxms",
  "personas": ["gamer", "high value customer"],
  "count": 2
}
```

### GET /summary/{user_session}
Get full user summary including personas.

**Example:**
```bash
curl http://localhost:8010/summary/rwzpzcgkxms
```

**Response:**
```json
{
  "user_session": "rwzpzcgkxms",
  "personas": ["gamer", "high value customer"],
  "total_personas": 2
}
```

### GET /health
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "service": "ingestion",
  "redis": "connected",
  "kafka": "connected"
}
```

## Troubleshooting

**Services won't start?**
```bash
# Check ports are free
lsof -i :6379,8010,9092,9093

# Remove old containers and data
docker-compose down -v

# Rebuild from scratch
docker-compose up --build
```

**Kafka connection issues?**
```bash
# List Kafka topics
docker exec -it kafka kafka-topics --bootstrap-server localhost:9092 --list

# Should see: user-events
```

**Redis connection issues?**
```bash
# Test Redis connection
docker exec -it redis redis-cli ping
# Should respond: PONG
```

**Check engine is consuming events?**
```bash
# View engine logs - should show "Received event: ..."
docker-compose logs -f engine
```

## Environment Variables

Key variables in `.env`:

- `REDIS_HOST` - Redis hostname (default: redis)
- `REDIS_PASSWORD` - Redis password (default: empty)
- `KAFKA_BOOTSTRAP_SERVERS` - Kafka connection (default: kafka:9092)

## Project Structure

```
backend/
├── ingest/           # Ingestion service (FastAPI)
│   ├── main.py       # API endpoints for event ingestion
│   ├── Dockerfile
│   └── requirements.txt
├── engine/           # Rules engine (Kafka consumer)
│   ├── main.py       # Kafka consumer + Redis storage
│   ├── rules_engine.py   # Persona identification logic
│   ├── schemas.py    # Pydantic models
│   ├── Dockerfile
│   └── python_requirements.txt
├── tests/            # Test suite
│   ├── test_integration.py   # End-to-end integration test
│   ├── test_rules_engine.py  # Rules engine unit tests
│   ├── test_db.py            # Database tests
│   └── test_health.py        # Health check tests
├── requirements.txt  # All deps (for local dev/testing)
├── docker-compose.yml
└── .env
```

### Why Separate Requirements Files?

Each Docker service builds independently:
- **Root `requirements.txt`**: All dependencies for local development/testing
- **`ingest/requirements.txt`**: Only FastAPI + Kafka (lean container)
- **`engine/python_requirements.txt`**: Only Kafka + Redis (lean container)

This keeps Docker images small and services independently deployable.
