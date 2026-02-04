# Quick Start Guide

# - Angelos
## For deving 
# Run docker compose up kafka
# Run docker compose up api
# on seperate terminals to be able to seperate print outputs for debugging
# you may need to run on sudo privalages if on linux for some reason

## Start the System

```bash
cd backend
docker-compose up -d
```

Wait 30 seconds for services to initialize.

## Check Service Health

### Container Status

```bash
docker-compose ps
```

All services should show "healthy" or "running".

### Redis Health

```bash
docker exec -it context-engine-redis redis-cli ping
# Expected: PONG
```

### Redpanda Health

```bash
docker exec -it context-engine-redpanda rpk cluster health
# Expected: Healthy: true
```

### List Kafka Topics

```bash
docker exec -it context-engine-redpanda rpk topic list
```

## View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f redis
docker-compose logs -f redpanda
docker-compose logs -f api
docker-compose logs -f ingestion

# Filter for errors
docker-compose logs | grep -i error
```

## Stop Services

```bash
docker-compose down
```

Remove data volumes:
```bash
docker-compose down -v
```

## Troubleshooting

**Services won't start?**
- Check ports are free: `lsof -i :8000,6379,19092`
- Remove old containers: `docker-compose down -v`
- Rebuild: `docker-compose up -d --build`

**Redis not responding?**
- Check logs: `docker-compose logs redis`
- Verify container is running: `docker ps | grep redis`

**Redpanda issues?**
- Check logs: `docker-compose logs redpanda`
- Wait longer for startup (Redpanda can take 30+ seconds)
