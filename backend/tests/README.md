# Backend Tests

## Test Types

### Unit Tests
Tests that don't require external services (fast, run in CI).

**Files:**
- `test_rules_engine.py` - Rules engine unit tests
- `test_db.py` - Database connection tests (uses Redis from CI)
- `test_health.py` - Health check tests

**Run unit tests:**
```bash
pytest -m "not integration" tests/
```

### Integration Tests
Tests that require full Docker stack (Kafka, Redis, Ingest, Engine).

**Files:**
- `test_api_endpoints.py` - Full API integration tests
- `test_integration.py` - End-to-end pipeline tests

**Run integration tests:**
```bash
# First start services
docker-compose up -d kafka redis ingest engine

# Then run tests
pytest -m integration tests/
# OR
python tests/test_api_endpoints.py
```

## Running in CI

The GitLab CI pipeline runs **only unit tests** to avoid requiring the full Docker stack:

```yaml
script:
  - pytest -m "not integration" tests/
```

## Running Locally

### All Tests
```bash
# Start services
docker-compose up -d

# Run all tests
pytest tests/ -v
```

### Unit Tests Only
```bash
pytest -m "not integration" tests/ -v
```

### Integration Tests Only
```bash
# Make sure services are running
docker-compose up -d

pytest -m integration tests/ -v
```

### Specific Test File
```bash
pytest tests/test_rules_engine.py -v
```

## Test Markers

Tests are marked with pytest markers:
- `@pytest.mark.integration` - Requires full Docker stack
- `@pytest.mark.unit` - No external dependencies (optional, default)

## Troubleshooting

### Integration Tests Fail with Connection Error
```
ConnectionError: Failed to establish a new connection: [Errno 111] Connection refused
```

**Solution:** Start the services first:
```bash
cd backend
docker-compose up -d kafka redis ingest engine
sleep 10  # Wait for services to initialize
pytest tests/test_api_endpoints.py -v
```

### Redis Connection Fails in Unit Tests
Make sure Redis is running (even for unit tests):
```bash
docker-compose up -d redis
```

### Tests Pass Locally but Fail in CI
- Check if test is marked as `@pytest.mark.integration`
- Integration tests are skipped in CI
- Only unit tests run in CI pipeline
