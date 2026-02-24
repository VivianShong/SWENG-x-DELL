# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

User Context Engine - A real-time user context tracking and decision engine that processes browser events to build intelligent user profiles and detect behavioral signals.

**Architecture Flow:**
```
Browser Events → FastAPI API → Kafka Queue → Ingestion Service → Database
```

## Technology Stack

- **Frontend**: Next.js 16, React 19, TypeScript, TailwindCSS
- **Backend**: Python FastAPI, Uvicorn
- **Message Queue**: Kafka (Confluent Platform)
- **Cache**: Redis
- **Containerization**: Docker Compose

## Development Commands

### Backend

Navigate to backend directory for all backend commands:
```bash
cd backend
```

**Start all services (production-like):**
```bash
docker-compose up -d
# Wait 30 seconds for services to initialize
```

**Development mode (separate terminals for debugging):**
```bash
# Terminal 1 - Start Kafka
docker-compose up kafka

# Terminal 2 - Start API
docker-compose up api
```

**Health checks:**
```bash
# Container status
docker-compose ps

# List Kafka topics
docker exec -it context-engine-redpanda rpk topic list

# View logs
docker-compose logs -f              # All services
docker-compose logs -f api          # API only
docker-compose logs -f kafka        # Kafka only
docker-compose logs | grep -i error # Filter errors
```

**Stop services:**
```bash
docker-compose down      # Stop services
docker-compose down -v   # Stop and remove volumes (clears data)
```

**Run tests:**
```bash
python -m pytest tests/test_health.py -v
```

**Troubleshooting:**
```bash
# Check if ports are free
lsof -i :8000,9092,9093

# Remove old containers and rebuild
docker-compose down -v
docker-compose up -d --build
```

### Frontend

Navigate to frontend directory:
```bash
cd frontend
```

**Development:**
```bash
npm run dev      # Start dev server on http://localhost:3000
npm run build    # Build for production
npm start        # Start production server
npm run lint     # Run ESLint
```

## Architecture Details

### Backend Structure

```
backend/
├── engine/          # FastAPI application
│   ├── main.py      # Entry point (FastAPI app, uvicorn server)
│   └── schemas.py   # Pydantic models (Event, Product, Interaction)
├── api/             # API layer (placeholder)
├── ingestion/       # Ingestion service (placeholder)
├── common/          # Shared utilities
└── tests/           # Test suite
```

**Key Components:**

1. **engine/main.py**: FastAPI application entry point
   - Runs on port 8000
   - Currently basic "Hello World" endpoint
   - Will handle event ingestion endpoints

2. **engine/schemas.py**: Pydantic validation models
   - `Event`: User event schema (persona, event_time, event_type, user_id, user_session)
   - `Product`: Product information (category, brand, price)
   - `Interaction`: User interaction details (type, target, clicks_detected)

3. **Docker Services**:
   - **api** (engine): FastAPI app running in Docker
   - **kafka**: Confluent Kafka on ports 9092 (client) and 9093 (controller)
   - **redis**: Redis cache on ports 9082/9083 (password: `yourpassword`)

### Frontend Structure

```
frontend/
├── app/
│   ├── page.tsx         # Homepage - fetches product list from /data/items.json
│   ├── layout.tsx       # Root layout
│   ├── globals.css      # Global styles
│   └── viewProduct/     # Product detail page
└── public/
    └── data/
        └── items.json   # Product data
```

**Key Features:**
- Event capturing with frontend/public/tracker.js
- Client-side rendering with `'use client'`
- Product listing fetches from `/data/items.json`
- Product detail pages via query param `?id=`
- Dark mode support with Tailwind
- TypeScript path alias: `@/*` maps to root

### Event Tracking

The frontend uses `public/tracker.js` to capture user events. Events are automatically tracked for:
- Product page views (when landing on a product page)
- Product link clicks (when clicking from homepage to product page)

**Event JSON Schema:**

```json
{
  "event_time": "2026-02-05T13:36:47.736Z",
  "event_type": "view",
  "product_id": 4,
  "category_code": "electronics.laptop",
  "product_details": {
    "name": "Latitude 7440 Business Laptop",
    "description": "Secure and reliable business-class laptop with enterprise-grade features, long battery life, and a compact 14-inch form factor."
  },
  "brand": "dell",
  "price": 1499.99,
  "user_id": 637798632,
  "user_session": "rwzpzcgkxms"
}
```

**Field Descriptions:**
- `event_time` (string, ISO 8601): Timestamp when event occurred
- `event_type` (string): Type of event - currently "view" for product views
- `product_id` (number): Unique product identifier from items.json
- `category_code` (string): Hierarchical category (e.g., "electronics.laptop", "electronics.monitor")
- `product_details` (object): Product information
  - `name` (string): Product name
  - `description` (string): Full product description
- `brand` (string): Product brand (e.g., "dell", "alienware")
- `price` (number): Product price in euros
- `user_id` (number): Persistent user identifier (stored in localStorage)
- `user_session` (string): Session identifier (stored in localStorage)

**User Identity:**
- `user_id`: Random 9-digit number, persists across sessions
- `user_session`: Random alphanumeric string, persists across page loads

### Service Communication

- **Frontend**: Runs on port 3000 (Next.js dev server)
- **Backend API**: Runs on port 8000 (FastAPI in Docker)
- **Kafka**: Ports 9092 (internal), 9093 (controller)
- **Redis**: Ports 9082, 9083

All backend services communicate via `context-engine-network` Docker bridge network.

## Development Notes

### Backend Development

- Backend services run inside Docker containers
- API service auto-installs requirements on startup: `pip install -r python_requirements.txt && python main.py`
- The `engine` directory is mounted as volume for hot-reloading
- Kafka environment uses KRaft mode (no Zookeeper)
- May need sudo privileges on Linux for Docker operations

### Frontend Development

- Uses Next.js App Router (not Pages Router)
- Client components required for hooks (`'use client'`)
- Path imports use `@/*` alias
- Strict TypeScript mode enabled
- ESLint configured for Next.js + TypeScript

### Testing

- Backend uses pytest
- Health check tests verify Docker service availability
- Tests can auto-start Docker services if not running
- Wait 30 seconds after starting services for health checks to pass

## Environment Variables

Backend `.env` and `.env.local` files exist but specific variables not documented.

## Project Structure Notes

### Requirements Files
- **Root `requirements.txt`**: All dependencies for local development and testing
- **`ingest/requirements.txt`**: Only ingest service deps (FastAPI, Kafka client)
- **`engine/python_requirements.txt`**: Only engine deps (Kafka client, Redis)

**Why separate?** Each Docker service builds independently with minimal dependencies for lean containers.

### Test Organization
- All tests live in `backend/tests/` directory
- Integration tests use naming pattern `test_integration*.py`
- Unit tests for specific modules: `test_rules_engine.py`, `test_db.py`, etc.

## Common Development Workflow

1. **Starting fresh:**
   ```bash
   cd backend
   docker-compose down -v          # Clean state
   docker-compose up -d            # Start services
   # Wait 30 seconds
   docker-compose ps               # Verify health
   ```

2. **Frontend + Backend development:**
   ```bash
   # Terminal 1
   cd backend
   docker-compose up api kafka

   # Terminal 2
   cd frontend
   npm run dev
   ```

3. **Making backend changes:**
   - Edit files in `backend/engine/`
   - Changes auto-reload (volume mounted)
   - Check logs: `docker-compose logs -f api`

4. **Running tests:**
   ```bash
   cd backend
   python -m pytest tests/ -v
   ```
