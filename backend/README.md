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
```

## Project Structure

```
backend/
├── docker-compose.yml       # Orchestrates all services
├── requirements.txt         # Python dependencies
├── .env                     # Environment configuration
│
├── api/                     # FastAPI Web Server
│   └── Dockerfile
│
├── ingestion/               # Event Stream Processor
│   └── Dockerfile
│
└── common/                  # Shared utilities
```

## Prerequisites

- Docker & Docker Compose


## Backend Setup

### Start All Services

```bash
cd backend
docker-compose up -d
```

This starts:
- **Redis** on `localhost:6379`
- **Redpanda** (Kafka) on `localhost:19092`
- **API** on `http://localhost:8000`
- **Ingestion** service (background)

### Start Infrastructure Only

If you want to run only Redis and Redpanda (without the API and ingestion services):

```bash
docker-compose up redis redpanda -d
```

### Rebuild Services

```bash
docker-compose up -d --build
```

## Health Checks

### Check Container Status

```bash
docker-compose ps
```

All services should show as "healthy" or "running".

### Check Individual Service Health

**Redis:**
```bash
docker exec -it context-engine-redis redis-cli ping
# Expected: PONG
```

**Redpanda:**
```bash
docker exec -it context-engine-redpanda rpk cluster health
# Expected: Healthy: true
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f redis
docker-compose logs -f redpanda
docker-compose logs -f api
docker-compose logs -f ingestion
```

## Stopping Services

```bash
docker-compose down
```

Remove volumes (clears all data):
```bash
docker-compose down -v
```

## Configuration

In the root of the folder `/backend`, create a new file called `.env` and copy the content from `.env.example`.

Edit `.env` to customize:

```bash
# Redis
REDIS_HOST=redis
REDIS_PORT=6379

# Kafka/Redpanda
KAFKA_BOOTSTRAP_SERVERS=redpanda:9092
KAFKA_TOPIC_EVENTS=user-events

# Logging
LOG_LEVEL=INFO
```

## Troubleshooting

### Containers won't start
- Check if ports are free: `lsof -i :8000,6379,19092`
- Remove old containers: `docker-compose down -v`
- Rebuild: `docker-compose up -d --build`

### Redis connection issues
- Check if Redis container is running: `docker ps`
- Verify Redis health: `docker-compose ps`
- Check logs: `docker-compose logs redis`

### Redpanda/Kafka issues
- Check Redpanda health: `docker-compose logs redpanda`
- Verify topics: `docker exec -it context-engine-redpanda rpk topic list`

## License

MIT
