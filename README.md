**Running the project locally**

_PREREQUISITES_
- Docker Desktop installed and Running
- Node.js installed (for frontend)

First, cd to \sweng26_group29_dellusercontextengine

**Mock data & clustering bootstrap**

The backend automatically starts a mock data generator alongside all other services.

- By default it runs 5 simulated users at 1 event/sec (good for ongoing simulation).
- To pre-seed enough data for clustering on first run, set `MOCK_SEED_EVENTS`:

```
MOCK_SEED_EVENTS=500 MOCK_USERS=50 docker compose up --build
```

This sends 500 events at full speed across 50 users before switching to the normal rate, giving the clustering engine enough rows to calculate baselines (~60 seconds after startup).

Optional tuning via environment variables:
| Variable | Default | Description |
|---|---|---|
| `MOCK_SEED_EVENTS` | `0` | Events to send at startup for clustering bootstrap |
| `MOCK_USERS` | `5` | Number of concurrent simulated users |
| `MOCK_RATE` | `1.0` | Seconds between events in normal mode |

**1. Start backend**
Run in a terminal:
```
docker compose up --build
```

**2. Start the frontend**

Run in a new terminal:
```
cd frontend
npm install
npm run dev
```
Open the URL shown in the terminal (usually http://localhost:3000).

**3. Verify the events are flowing**
click a round the website.
in the ingesteion terminal, you should see:
```
_Forwarding event to Kafka: {...}
POST /events 200 OK_
```


To stop the services, you can press Ctrl + C in each terminal.

