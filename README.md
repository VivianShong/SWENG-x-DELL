**Running the project locally**

_PREREQUISITES_
- Docker Desktop installed and Running
- Node.js installed (for frontend)

First, cd to \sweng26_group29_dellusercontextengine

**1. Start Kafka (backend)**

Run in a terminnal:
```
cd backend
docker compose up Kafka
```

**2. Start the ingestion service**

Run in a new terminal:
```
cd backend
docker compose up ingest
```

If you've made code changes, then run:
`docker compose up --build ingest` 

**3. Start the frontend**

Run in a new terminal:
```
cd frontend
npm install
npm run dev
```
Open the URL shown in the terminal (usually http://localhost:3000).

4. Verify the events are flowing
click a round the website.
in the ingesteion terminal, you should see:
```
_Forwarding event to Kafka: {...}
POST /events 200 OK_
```


To stop the services, you can press Ctrl + C in each terminal.

