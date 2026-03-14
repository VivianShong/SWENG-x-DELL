# Quick Start Guide

## Running the Complete System

### Prerequisites
- Docker Desktop installed and running
- Node.js installed (for frontend)

### Step 1: Start Backend Services

First, create a file in the backend root named `.env` and copy the contents of `.env.example` to it. Fill in the values.

```bash
cd backend

# Start all backend services
docker-compose up -d kafka redis ingest engine

# Wait 10 seconds for services to initialize
```

**Verify services are running:**
```bash
docker-compose ps

# All services should show "Up" status
```

### Step 2: Start Frontend

Open a new terminal:

```bash
cd frontend

# Install dependencies (first time only)
npm install

# Start development server
npm run dev
```

The frontend will be available at http://localhost:3000

### Step 3: Test the System

**Option A: Run Integration Test**
```bash
cd backend
python -m pytest tests/test_integration.py -v

# Should see:
# ✓ Redis connection successful
# ✓ Event 1/5 sent successfully
# ...
# ✓ Personas identified: ['gamer', 'high value customer']
# === Integration Test PASSED ===
```

**Option B: Test with Frontend**

1. **Open frontend in browser:** http://localhost:3000

2. **Click on products** to generate events

3. **View ingestion logs** (in another terminal):
   ```bash
   cd backend
   docker-compose logs -f ingest

   # You should see:
   # Forwarding event to Kafka: {...}
   # POST /events 200 OK
   ```

4. **View rules engine logs** to see persona identification:
   ```bash
   docker-compose logs -f engine

   # You should see:
   # Received event: {...}
   # Session xyz: Identified personas {'gamer', 'high value customer'}
   ```

5. **Check Redis for stored personas:**
   ```bash
   docker exec -it redis redis-cli

   # List all user sessions
   KEYS user:*

   # Get personas for a specific session (replace with actual session ID)
   HGET user:rwzpzcgkxms personas
   ```

## Development Mode (Separate Terminals)

For better debugging with separate output streams:

```bash
# Terminal 1 - Kafka
cd backend
docker-compose up kafka

# Terminal 2 - Redis
cd backend
docker-compose up redis

# Terminal 3 - Ingestion Service
cd backend
docker-compose up ingest

# Terminal 4 - Rules Engine
cd backend
docker-compose up engine

# Terminal 5 - Mock data generator
docker-compose up mock-data

# Terminal 6 - Frontend
cd frontend
npm run dev
```

## Stopping Services

```bash
# Stop all backend services
cd backend
docker-compose down

# Stop and remove all data (clean slate)
docker-compose down -v
```

## Troubleshooting

### Services won't start
```bash
cd backend

# Check if ports are in use
lsof -i :6379,8010,9092,9093

# Clean everything and restart
docker-compose down -v
docker-compose up -d --build
```

### No events flowing
1. Check frontend console for errors
2. Check ingestion service logs: `docker-compose logs ingest`
3. Verify ingestion endpoint: `curl http://localhost:8010/events`

### Personas not being identified
1. Check rules engine logs: `docker-compose logs engine`
2. Verify Kafka connection: `docker exec -it kafka kafka-topics --bootstrap-server localhost:9092 --list`
3. Check Redis connection: `docker exec -it redis redis-cli ping`

### Build fails after code changes
```bash
cd backend
docker-compose up --build engine  # Rebuild specific service
```

## Querying Personas via API

After events have been processed, query personas via the API:

```bash
# Get personas for a session
curl http://localhost:8010/personas/your-session-id

# Get full summary
curl http://localhost:8010/summary/your-session-id

# Check service health
curl http://localhost:8010/health
```

**Example response:**
```json
{
  "user_session": "rwzpzcgkxms",
  "personas": ["gamer", "high value customer"],
  "count": 2
}
```

## Testing Persona Rules

To test persona identification, click on products that match these patterns:

**Dell Loyal Customer** (need 80%+ Dell clicks):
- Click on 4+ Dell laptops or monitors
- Click on max 1 non-Dell product

**High Value Customer** (need 5+ items >€2000):
- Click on Alienware Aurora (€2199.99) - 3 times
- Click on Precision Workstation (€2899.99) - 2 times

**Gamer** (need 5+ gaming products):
- Click on products with "gaming" in description
- Alienware Aurora, Gaming monitors, Gaming keyboards, etc.
