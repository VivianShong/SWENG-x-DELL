# User Context Engine

A real-time user context tracking and decision engine built for a mocked e-commerce website. It captures browser events as users browse products, builds behavioural profiles for each session, and uses those profiles to drive personalised product recommendations. This is designed to be configurable for any website to recommend users with items and pages. The system admin can also view the user statistics, manage the clusters, persona and recommendations, and track the energy consumption and CO₂ emissions of the system.

**How it works:**

1. The **frontend** (Next.js) displays products and injects a tracker script that fires events (views, clicks) on user interactions.
2. The **Ingest API** receives those events, validates them, and publishes them to Kafka. It also serves real-time product recommendations back to the frontend using an item-item collaborative filtering model trained on historical purchase data.
3. The **Engine** consumes events from Kafka, applies a rules engine to classify sessions into behavioural personas (e.g. _budget shopper_, _brand loyalist_, _enterprise buyer_), runs k-means clustering to group similar users, and persists all features to PostgreSQL and Redis. As it processes each event it also tracks estimated energy consumption and CO₂ emissions per session, which are exposed as Prometheus metrics and visualised in Grafana.

**Architecture:**
```
Browser Events → Ingest API → Kafka ──► Engine ─► PostgreSQL
                    │                          └─► Redis
                    │                          └─► Prometheus metrics (energy / CO₂)
                    └─► Recommendations (item-item CF)
                                        ↑
                                   DB Seed (on first run)
```

**Services:**
| Service | Description | Port |
|---|---|---|
| Ingest | FastAPI — receives events, publishes to Kafka, serves recommendations | 8010 |
| Engine | Rules engine + clustering — builds personas, exposes Prometheus metrics | 8001 (metrics) |
| Kafka | Message queue (KRaft mode, no Zookeeper) | 9092 |
| PostgreSQL | Persistent store for raw events and user features | 5433 |
| Redis | Cache for session personas (fast per-request lookups) | 6380 |
| Adminer | Database browser UI | 8080 |
| Grafana | Energy & performance dashboards (reads from Prometheus) | 3002 |
| Prometheus | Scrapes metrics from the Engine | 9090 |
| Frontend | Next.js product storefront | 3000 |

---

## Prerequisites

| Tool | Version | Notes |
|---|---|---|
| Docker Desktop | Latest | Must be running before starting services |
| Node.js | v18 or later | Required for the frontend only |

---

## Running the Project Locally

**First run — starts all services and seeds the database automatically:**

```bash
cd backend
docker compose up --build
```

The `db-seed` service runs once on startup and populates PostgreSQL with initial data. Wait ~30 seconds for all services to become healthy before using the app.

**Rerunning from a clean state** (clears all data and rebuilds):

```bash
cd backend
docker compose down -v
docker compose up --build
```

> Use `docker compose down -v` whenever you want a fresh database — the `-v` flag removes the persistent volumes.

**Start the frontend** (in a separate terminal):

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).


**Start the dashboard** (in a separate terminal):

```bash
cd dashboard
npm install
npm run dev
```

Open [http://localhost:3001](http://localhost:3001).


---

## Verifying Events are Flowing

Browse the frontend and click around. In the ingest service logs you should see:

```
Forwarding event to Kafka: {...}
POST /events 200 OK
```

Check logs with:

```bash
cd backend
docker compose logs -f ingest    # Ingest service
docker compose logs -f engine    # Engine / persona classification
```

---

## Stopping Services

```bash
# Stop services, keep data
docker compose down

# Stop services, wipe all data
docker compose down -v
```
