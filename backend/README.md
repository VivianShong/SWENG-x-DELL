# User Context Engine

A real-time user context tracking and decision engine that processes browser events to build intelligent user profiles and detect behavioral signals.

## Architecture

```
┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│   Browser    │────────▶│  FastAPI     │────────▶│   KRft       │
│  (Events)    │  HTTP   │     API      │  Kafka  │   (Queue)    │
└──────────────┘         └──────────────┘         └──────────────┘
                                                          │
                                                          ▼
                        ┌──────────────┐         ┌──────────────┐
                        │    DB        │◀────────│  Ingestion   │
                        │  (Storage)   │         │   Service    │
                        └──────────────┘         └──────────────┘
```

## Project Structure

```
backend
├── common
├── docker-compose-env-docs.md
├── docker-compose.yml
├── engine
│   ├── Dockerfile
│   ├── main.py
│   ├── python_requirements.txt
│   └── schemas.py
├── QUICK_START.md
├── README.md
└── tests
    ├── load_dataset.py
    └── test_health.py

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
- **API** on `http://localhost:8000`
- **kafka** service (background)

## Health Checks

### Check Container Status

```bash
docker-compose ps
```

All services should show as "healthy" or "running".

### Check Individual Service Health

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f api
docker-compose logs -f kafka
```

## Stopping Services

```bash
docker-compose down
```

Remove volumes (clears all data):
```bash
docker-compose down -v
```
## License

MIT
