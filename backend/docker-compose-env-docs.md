# Docker Compose .env Files and Environment Variables Documentation

## 1. What is a .env file in Docker Compose context and how it works

A `.env` file in Docker Compose is a configuration file that stores environment variables for your application stack. Docker Compose automatically loads this file when you run commands like `docker compose up` or `docker compose config`.

### How it works:
- **Automatic Loading**: Docker Compose looks for `.env` files in the project directory by default
- **Variable Interpolation**: Variables in `.env` can be referenced in `docker-compose.yml` using `${VARIABLE_NAME}` syntax
- **Environment Injection**: Variables are passed to containers that use the `env_file` or `environment` attributes
- **Override Behavior**: Shell environment variables override `.env` file values, and command-line `-e` flags override both

### Example from your project:
```bash
# .env file content
REDIS_HOST=redis
REDIS_PORT=6379
LOG_LEVEL=INFO

# Usage in docker-compose.yml
services:
  api:
    env_file:
      - .env
    environment:
      - REDIS_HOST=${REDIS_HOST}
      - REDIS_PORT=${REDIS_PORT}
```

## 2. Where to find documentation for Docker Compose environment variables

### Official Documentation Sources:
1. **Docker Compose Environment Variables Official Docs**:
   - https://docs.docker.com/compose/how-tos/environment-variables/set-environment-variables/
   - https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/

2. **Environment Variable Precedence**:
   - https://docs.docker.com/compose/environment-variables/envvars-precedence/

3. **Best Practices**:
   - https://docs.docker.com/compose/how-tos/environment-variables/best-practices/

4. **Service Dependencies and Startup Order**:
   - https://docs.docker.com/compose/how-tos/startup-order/

## 3. Environment Variables Available for Your Services

### Kafka (confluentinc/cp-kafka)

#### Key Environment Variables:
```yaml
# Basic Kafka Configuration
KAFKA_BROKER_ID: 1
KAFKA_ZOOKEEPER_CONNECT: zookeeper:2181
KAFKA_ADVERTISED_LISTENERS: PLAINTEXT://localhost:9092
KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1

# Performance and Security
KAFKA_HEAP_OPTS: "-Xmx1G -Xms1G"
KAFKA_JMX_PORT: 9101
KAFKA_AUTO_CREATE_TOPICS_ENABLE: "true"
KAFKA_DELETE_TOPIC_ENABLE: "true"

# Networking (for your setup with internal/external)
KAFKA_LISTENER_SECURITY_PROTOCOL_MAP: PLAINTEXT:PLAINTEXT,PLAINTEXT_HOST:PLAINTEXT
KAFKA_INTER_BROKER_LISTENER_NAME: PLAINTEXT
```

#### Conversion Rules from properties files:
1. Prefix with `KAFKA_`
2. Convert to uppercase
3. Replace `.` with `_`
4. Replace `_` with `__`
5. Replace `-` with `___`

#### Documentation:
- https://docs.confluent.io/platform/current/installation/docker/config-reference.html
- https://hub.docker.com/r/confluentinc/cp-kafka

### Zookeeper (confluentinc/cp-zookeeper)

#### Key Environment Variables:
```yaml
# Already in your setup
ZOOKEEPER_CLIENT_PORT: 2181
ZOOKEEPER_TICK_TIME: 2000

# Additional useful configurations
ZOOKEEPER_SYNC_LIMIT: 2
ZOOKEEPER_MAX_CLIENT_CNXNS: 60
ZOOKEEPER_DATA_DIR: /var/lib/zookeeper/data
ZOOKEEPER_LOG_DIR: /var/lib/zookeeper/log
```

#### Documentation:
- https://docs.confluent.io/platform/current/installation/docker/config-reference.html
- https://hub.docker.com/r/confluentinc/cp-zookeeper

### Redis (redis:7-alpine)

#### Key Environment Variables:
```yaml
# Authentication
REDIS_PASSWORD: your_secure_password

# Configuration via command in docker-compose.yml
command: redis-server --requirepass ${REDIS_PASSWORD} --appendonly yes

# Memory and Persistence
REDIS_MAXMEMORY: 256mb
REDIS_MAXMEMORY_POLICY: allkeys-lru
```

#### Alternative: Use redis.conf file
```yaml
services:
  redis:
    image: redis:7-alpine
    volumes:
      - ./redis.conf:/usr/local/etc/redis/redis.conf
      - redis_data:/data
    command: redis-server /usr/local/etc/redis/redis.conf
```

#### Documentation:
- https://hub.docker.com/_/redis
- https://redis.io/docs/latest/operate/oss_and_stack/install/install-stack/docker/

### Custom Python Services (api/ingestion)

#### Your current setup environment variables:
```yaml
# Service Discovery
REDIS_HOST: redis
REDIS_PORT: 6379
KAFKA_BOOTSTRAP_SERVERS: kafka:9092

# Application Configuration
REDIS_DB: 0
LOG_LEVEL: INFO

# Additional useful variables
API_HOST: 0.0.0.0
API_PORT: 8000
API_RELOAD: True

# Context Engine Configuration
RAGE_CLICK_THRESHOLD: 5
CART_ABANDON_TIMEOUT: 300
HIGH_INTENT_VIEW_COUNT: 3

# Kafka Topic Configuration
KAFKA_TOPIC_EVENTS: user-events
KAFKA_CONSUMER_GROUP: context-engine-processors
```

## 4. Docker Compose Service Orchestration Model

### Service Dependencies and Startup Order

#### Basic `depends_on` (Startup Order Only):
```yaml
services:
  api:
    depends_on:
      - redis  # Only ensures redis starts before api
```

#### Advanced `depends_on` with Health Checks (Readiness):
```yaml
services:
  api:
    depends_on:
      redis:
        condition: service_healthy  # Waits until redis is ready
      kafka:
        condition: service_healthy  # Waits until kafka is ready
```

#### Health Check Configuration:
```yaml
services:
  redis:
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s      # Check every 5 seconds
      timeout: 3s       # Timeout after 3 seconds
      retries: 5        # Allow 5 failures before marking as unhealthy
      start_period: 10s # Grace period before first health check
```

### Service Orchestration Patterns

#### Pattern 1: Infrastructure First (Your Current Setup)
```yaml
# 1. Infrastructure services start first
services:
  redis:
    # Health check ensures readiness
  zookeeper:
    # Health check ensures readiness  
  kafka:
    depends_on:
      zookeeper:
        condition: service_healthy
  
  # 2. Application services wait for infrastructure
  api:
    depends_on:
      redis:
        condition: service_healthy
      kafka:
        condition: service_healthy
  
  ingestion:
    depends_on:
      redis:
        condition: service_healthy
      kafka:
        condition: service_healthy
```

#### Pattern 2: Service-to-Service Dependencies
```yaml
services:
  database:
    healthcheck: { test: ["CMD", "pg_isready"] }
  
  backend:
    depends_on:
      database:
        condition: service_healthy
    environment:
      DATABASE_URL: postgresql://dbuser:password@database:5432/dbname
  
  frontend:
    depends_on:
      backend:
        condition: service_healthy
```

### How Orchestration Works Internally:

1. **Dependency Graph**: Docker Compose builds a dependency graph from `depends_on`, `links`, `volumes_from`
2. **Topological Sort**: Services are ordered based on dependencies
3. **Sequential Startup**: Services start in dependency order
4. **Health Check Polling**: For `condition: service_healthy`, Compose polls health status
5. **Graceful Shutdown**: Services stop in reverse dependency order

## 5. Best Practices for .env File Structure and Security

### File Structure Best Practices:

#### Organize by Service/Purpose:
```bash
# ===========================================
# Infrastructure Configuration
# ===========================================

# Redis Configuration
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=your_secure_redis_password

# Kafka Configuration  
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
KAFKA_TOPIC_EVENTS=user-events
KAFKA_CONSUMER_GROUP=context-engine-processors

# ===========================================
# Application Configuration
# ===========================================

# API Service
API_HOST=0.0.0.0
API_PORT=8000
API_RELOAD=True

# Context Engine Logic
RAGE_CLICK_THRESHOLD=5
CART_ABANDON_TIMEOUT=300
HIGH_INTENT_VIEW_COUNT=3

# ===========================================
# Environment Configuration
# ===========================================

LOG_LEVEL=INFO
ENVIRONMENT=development
```

### Security Best Practices:

#### 1. Environment-Specific .env Files:
```bash
# Development
.env.development

# Production  
.env.production

# Testing
.env.test
```

#### 2. Use with Compose Profiles:
```bash
# Load different env files
docker compose --env-file .env.production up
```

#### 3. Never Commit Sensitive Data:
```gitignore
# .gitignore
.env.production
.env.staging
*.key
*.pem
secrets/
```

#### 4. Use Docker Secrets for Production:
```yaml
services:
  api:
    secrets:
      - db_password
    environment:
      DB_PASSWORD_FILE: /run/secrets/db_password

secrets:
  db_password:
    external: true
```

#### 5. Variable Naming Conventions:
```bash
# Service-specific prefixing
REDIS_HOST=redis
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
API_PORT=8000

# Descriptive naming for application logic
RAGE_CLICK_THRESHOLD=5
CART_ABANDON_TIMEOUT=300

# Avoid generic names
# Bad: PASSWORD=secret123
# Good: REDIS_PASSWORD=redis_secret_123
```

#### 6. Validation and Type Safety:
```yaml
# Add default values in docker-compose.yml
environment:
  - REDIS_HOST=${REDIS_HOST:-redis}
  - REDIS_PORT=${REDIS_PORT:-6379}
  - LOG_LEVEL=${LOG_LEVEL:-INFO}
```

### Production Deployment Strategies:

#### Strategy 1: External Config Management
```yaml
# Use external config management tools
services:
  api:
    environment:
      REDIS_HOST: ${REDIS_HOST}
      REDIS_PASSWORD: ${REDIS_PASSWORD}
```

#### Strategy 2: ConfigMap/Secret Injection (Kubernetes)
```yaml
# In Kubernetes deployment
envFrom:
  - configMapRef:
      name: app-config
  - secretRef:
      name: app-secrets
```

#### Strategy 3: Runtime Variable Loading
```bash
# Load from multiple sources in order of precedence
docker compose \
  --env-file .env.defaults \
  --env-file .env.local \
  --env-file .env.production \
  up
```

### Monitoring and Debugging:

#### Check Environment Variables:
```bash
# Verify what variables are loaded
docker compose config

# Check container environment
docker exec <container_name> env

# Test interpolation
docker compose run --rm api python -c "import os; print(os.environ)"
```

#### Common Issues and Solutions:

1. **Variable Not Found**: Check variable names match exactly (case-sensitive)
2. **Wrong Precedence**: Remember CLI > Shell > .env > Dockerfile ENV
3. **Health Check Failures**: Ensure health checks test actual service readiness
4. **Network Issues**: Use service names for inter-container communication

This documentation provides a comprehensive guide for your Docker Compose setup with focus on your specific Kafka, Zookeeper, Redis, and Python services configuration.
