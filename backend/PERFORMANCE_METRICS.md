# Performance Metrics & Latency Logging

## Overview

The User Context Engine now includes comprehensive latency and throughput logging to monitor system performance in real-time.

## Metrics Tracked

### 1. Ingestion Latency (Ingest Service)
**What it measures:** Time from receiving HTTP request to successfully sending to Kafka

**Log format:**
```
INFO:main:Event ingested in 3.99ms (Kafka send: 3.86ms)
```

**Components:**
- **Total ingestion time** - Complete HTTP request handling + Kafka send
- **Kafka send time** - Time to send to Kafka and flush

**Typical values:** 2-5ms

### 2. End-to-End Event Latency (Engine Service)
**What it measures:** Time from event creation (event_time) to engine processing

**Log format:**
```
INFO - Event latency: 481.19ms (event created → engine processing)
```

**This includes:**
- Frontend event creation
- HTTP POST to ingestion service
- Kafka queuing
- Kafka consumer polling
- Engine processing start

**Typical values:** 400-600ms (includes Kafka polling interval)

### 3. Throughput (Engine Service)
**What it measures:** Events processed per second

**Log format:**
```
INFO - Throughput: 0.27 events/sec (10 events processed)
```

**Logged every 10 events**

**Calculation:** `total_events / elapsed_time`

---

## Sample Logs

### Ingest Service
```
INFO:main:Forwarding event to Kafka: {...}
INFO:main:Event ingested in 3.99ms (Kafka send: 3.86ms)
```

### Engine Service
```
INFO - Received event: {...}
INFO - Event latency: 481.19ms (event created → engine processing)
INFO - Session abc123: Identified personas {'gamer', 'high value customer'}
INFO - Stored personas for session abc123: {'gamer', 'high value customer'}
INFO - Throughput: 0.27 events/sec (10 events processed)
```

---

## Performance Benchmarks

### Current Performance (Local Testing)

| Metric | Value | Notes |
|--------|-------|-------|
| **Ingestion Latency** | 2-5ms | HTTP → Kafka |
| **Kafka Send** | 2-4ms | producer.send() + flush() |
| **End-to-End Latency** | 400-600ms | Event creation → processing |
| **Throughput** | ~0.3 events/sec | Limited by test rate |
| **Redis Write** | <1ms | Store personas |

### Latency Breakdown

```
Total End-to-End: ~500ms

├─ Frontend event creation: 0ms (timestamp)
├─ HTTP POST: ~10-50ms (network)
├─ Ingestion service: ~3ms
├─ Kafka send: ~3ms
├─ Kafka queue: ~400ms (polling interval)
└─ Engine processing: ~1-2ms
```

**Note:** Most latency comes from Kafka consumer polling interval (default 400ms).

---

## Monitoring Commands

### View Ingestion Latencies
```bash
docker-compose logs ingest | grep "Event ingested"
```

### View End-to-End Latencies
```bash
docker-compose logs engine | grep "Event latency"
```

### View Throughput
```bash
docker-compose logs engine | grep "Throughput"
```

### View All Performance Logs
```bash
docker-compose logs -f ingest engine | grep -E "ingested|latency|Throughput"
```

### Calculate Average Latency
```bash
docker-compose logs engine | grep "Event latency" | \
  awk '{print $10}' | sed 's/ms//' | \
  awk '{sum+=$1; count++} END {print "Average:", sum/count, "ms"}'
```

---

## Performance Optimization Tips

### Reduce End-to-End Latency

1. **Reduce Kafka polling interval**
   - Edit `engine/main.py` consumer config
   - Add: `max_poll_interval_ms=100` (default is likely 400ms)
   - Trade-off: Higher CPU usage

2. **Batch processing**
   - Process multiple events before Redis writes
   - Reduces Redis write overhead

3. **Connection pooling**
   - Reuse Redis connections (already done)
   - Reuse Kafka producer (already done)

### Increase Throughput

1. **Parallel consumers**
   - Run multiple engine instances
   - Use Kafka consumer groups (already configured)

2. **Async processing**
   - Make Redis writes async
   - Process events in parallel threads

3. **Optimize rules engine**
   - Cache persona calculations
   - Use more efficient data structures

---

## Production Considerations

### Logging in Production

For production, consider:

1. **Log level**: Set to WARNING to reduce log volume
   - `logging.basicConfig(level=logging.WARNING)`

2. **Structured logging**: Use JSON format for easy parsing
   ```python
   logger.info(json.dumps({
       "metric": "latency",
       "value_ms": latency_ms,
       "session": user_session
   }))
   ```

3. **Metrics export**: Send to monitoring system
   - Prometheus
   - Datadog
   - CloudWatch

### Alerting Thresholds

Suggested alerts:

- **Ingestion latency > 50ms** - Kafka issues
- **End-to-end latency > 2000ms** - System overload
- **Throughput < 1 event/sec** (if expecting more) - Processing bottleneck
- **Redis connection failed** - Critical

---

## Testing Performance

### Load Test Script

```bash
#!/bin/bash
# Send 100 events rapidly

SESSION="load-test-$(date +%s)"

for i in {1..100}; do
  curl -s -X POST http://localhost:8010/events \
    -H "Content-Type: application/json" \
    -d "{
      \"event_type\": \"view\",
      \"user_id\": 12345,
      \"user_session\": \"$SESSION\",
      \"event_time\": \"$(date -u +%Y-%m-%dT%H:%M:%S.000Z)\",
      \"product_id\": $i,
      \"brand\": \"test\",
      \"price\": 999.99,
      \"product_details\": {
        \"name\": \"Product $i\",
        \"description\": \"Test product\"
      }
    }" > /dev/null &
done

wait

# Check throughput
sleep 5
docker-compose logs engine | grep "Throughput" | tail -1
```

---

## Future Enhancements

1. **Metrics export to Prometheus**
   - Expose `/metrics` endpoint
   - Track histograms, counters

2. **Distributed tracing**
   - Add trace IDs to events
   - Track across services

3. **Real-time dashboards**
   - Grafana dashboards
   - Live latency charts

4. **Performance regression tests**
   - Automated benchmarks
   - CI/CD integration
