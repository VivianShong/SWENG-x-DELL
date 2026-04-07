"""Rules engine consumer - processes events from Kafka, stores personas in Redis,
raw events and weighted user features in PostgreSQL."""

import hashlib
import json
import logging
import os
import threading
import time
from datetime import datetime

import psycopg2
import redis
from kafka import KafkaConsumer

import clustering
from db import EVENT_WEIGHTS, KNOWN_CATEGORIES, _slug, init_schema, insert_raw_events, load_recommendation_rules, upsert_user_features
from rules_engine import RulesEngine

from prometheus_client import start_http_server

from metrics import (
    session_energy_joules,
    session_co2_grams,
    event_counter,
    energy_histogram,
    system_energy_counter,
    system_carbon_counter,
)

# Start Prometheus metrics endpoint
start_http_server(8001)

DEDUP_TTL_SECONDS = 86400  # 24 hours

# Minimum number of events a session must have before it is eligible for
# cluster assignment. Below this threshold the feature vector is too sparse
# and cold-start sessions all collapse into the same cluster.
MIN_EVENTS_FOR_CLUSTERING = 10

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

BATCH_SIZE = 50
BATCH_TIMEOUT_SECS = 5
INACTIVITY_FLUSH_SECS = 2  # flush if no new events received for this long

# Average grid carbon intensity: grams of CO₂ per joule of energy consumed
CO2_PER_JOULE = 0.0005

# ---------------------------------------------------------------------------
# Connections
# ---------------------------------------------------------------------------

rules_engine = RulesEngine()

redis_host = os.getenv("REDIS_HOST", "localhost")
redis_password = os.getenv("REDIS_PASSWORD") or None
redis_port = int(os.getenv("REDIS_PORT", "6379"))

logger.info("Connecting to Redis at %s:%s", redis_host, redis_port)
redis_client = None
for attempt in range(1, 6):
    try:
        redis_client = redis.Redis(
            host=redis_host,
            password=redis_password,
            port=redis_port,
            decode_responses=True,
        )
        if redis_client.ping():
            logger.info("Successfully connected to Redis")
            break
    except Exception as exc:
        logger.error("Redis connection attempt %d/5 failed: %s", attempt, exc)
        if attempt < 5:
            time.sleep(2)
        else:
            raise RuntimeError("Failed to connect to Redis after 5 attempts") from exc

kafka_server = os.getenv("KAFKA_BOOTSTRAP_SERVER", "kafka:9092")
logger.info("Connecting to Kafka at %s", kafka_server)
consumer = None
for attempt in range(1, 11):
    try:
        consumer = KafkaConsumer(
            "user-events",
            bootstrap_servers=kafka_server,
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            auto_offset_reset="earliest",
            enable_auto_commit=False,
            group_id="rules-engine-group",
            # * Performance tuning: wait until at least 1KB is available before fetching
            fetch_min_bytes=1024,
            # * Cap the fetch wait so we never block longer than 500ms
            fetch_max_wait_ms=500,
            # * Pull up to 100 records per poll to align with batch processing
            max_poll_records=100,
        )
        logger.info("Successfully connected to Kafka")
        break
    except Exception as exc:
        logger.error("Kafka connection attempt %d/10 failed: %s", attempt, exc)
        if attempt < 10:
            time.sleep(5)
        else:
            raise RuntimeError("Failed to connect to Kafka after 10 attempts") from exc

postgres_host = os.getenv("POSTGRES_HOST", "postgres")
postgres_password = os.getenv("POSTGRES_PASSWORD") or None
postgres_user = os.getenv("POSTGRES_USER", "postgres")
postgres_db = os.getenv("POSTGRES_DB", "postgres")

logger.info("Connecting to PostgreSQL at %s", postgres_host)
pg_conn = None
for attempt in range(1, 6):
    try:
        pg_conn = psycopg2.connect(
            dbname=postgres_db,
            user=postgres_user,
            password=postgres_password,
            host=postgres_host,
        )
        logger.info("Successfully connected to PostgreSQL")
        break
    except Exception as exc:
        logger.error("PostgreSQL connection attempt %d/5 failed: %s", attempt, exc)
        if attempt < 5:
            time.sleep(2)
        else:
            raise RuntimeError("Failed to connect to PostgreSQL after 5 attempts") from exc

init_schema(pg_conn)

# ---------------------------------------------------------------------------
# Clustering scheduler
# ---------------------------------------------------------------------------

# In-memory baselines shared between the main thread and the clustering
# background thread.  Python GIL makes dict assignment atomic enough here.
_baselines: dict = clustering.load_baselines(pg_conn)
logger.info("Loaded %d baselines from DB", len(_baselines))

_pg_conn_params = dict(
    dbname=postgres_db,
    user=postgres_user,
    password=postgres_password,
    host=postgres_host,
)


def _compute_cluster_filter_presets(conn) -> dict:
    """Derive frontend boost presets (productCategory, brand, sortOrder) from cluster characteristics.

    product_category is determined from the dominant value in raw_events for each cluster
    (as tracked in the event payload), with gaming affinity as an override.
    Rules are loaded from the recommendation_rules table so they can be
    updated without redeploying code.
    """
    rules = load_recommendation_rules(conn)
    dell_threshold   = rules.get("dell_affinity_threshold",   0.3)
    high_price       = rules.get("high_price_threshold",      2000.0)
    low_price        = rules.get("low_price_threshold",       500.0)
    gaming_threshold = rules.get("gaming_affinity_threshold", 0.4)

    interest_cols = [f"interest_{_slug(c)}" for c in KNOWN_CATEGORIES]
    interest_sql = ", ".join(f"AVG(uf.{col}) AS {col}" for col in interest_cols)

    # Aggregate price + affinity + interest per cluster
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT
                uc.cluster_id,
                AVG(uf.avg_price) AS avg_price,
                AVG(uf.dell_click_count::float   / NULLIF(uf.total_events::float, 0)) AS dell_affinity,
                AVG(uf.gaming_click_count::float / NULLIF(uf.total_events::float, 0)) AS gaming_affinity,
                {interest_sql}
            FROM user_clusters uc
            JOIN user_features uf ON uc.user_session = uf.user_session
            GROUP BY uc.cluster_id
        """)
        col_names = [d[0] for d in cur.description]
        cluster_rows = cur.fetchall()

    cluster_stats = {str(r[0]): dict(zip(col_names, r)) for r in cluster_rows}

    # Dominant product_category per cluster from raw events
    with conn.cursor() as cur:
        cur.execute("""
            SELECT uc.cluster_id, re.product_category, COUNT(*) AS cnt
            FROM user_clusters uc
            JOIN raw_events re ON uc.user_session = re.user_session
            WHERE re.product_category IS NOT NULL
            GROUP BY uc.cluster_id, re.product_category
            ORDER BY uc.cluster_id, cnt DESC
        """)
        pc_rows = cur.fetchall()

    # Pick the most frequent product_category per cluster (first row after ORDER BY cnt DESC)
    dominant_category: dict[str, str] = {}
    for cluster_id, product_category, _cnt in pc_rows:
        cid = str(cluster_id)
        if cid not in dominant_category:
            dominant_category[cid] = product_category

    presets = {}
    for cid, cd in cluster_stats.items():
        avg_price       = float(cd.get("avg_price")        or 0)
        dell_affinity   = float(cd.get("dell_affinity")    or 0)
        gaming_affinity = float(cd.get("gaming_affinity")  or 0)

        # Top category_code by average interest score (for categoryCode filter)
        cat_scores = [
            (cat, float(cd.get(f"interest_{_slug(cat)}") or 0))
            for cat in KNOWN_CATEGORIES
        ]
        cat_scores.sort(key=lambda x: x[1], reverse=True)
        top_category = cat_scores[0][0] if cat_scores and cat_scores[0][1] > 0 else ""

        # Gaming affinity overrides the product_category from raw events
        if gaming_affinity > gaming_threshold:
            product_category = "gaming"
        else:
            product_category = dominant_category.get(cid, "consumer")

        top_brand  = "dell" if dell_affinity > dell_threshold else "all"

        if avg_price > high_price:
            sort_order = "price-desc"
        elif 0 < avg_price < low_price:
            sort_order = "price-asc"
        else:
            sort_order = "default"

        presets[cid] = {
            "productCategory": product_category,
            "categoryCode":    top_category or "all",
            "brand":           top_brand,
            "sortOrder":       sort_order,
        }

    return presets


def _sync_clusters_to_redis(conn) -> None:
    """Write each user's cluster_id to their Redis hash and store per-cluster filter presets."""
    try:
        presets = _compute_cluster_filter_presets(conn)
        for cluster_id, preset in presets.items():
            redis_client.set(f"cluster_filters:{cluster_id}", json.dumps(preset))
        logger.info("Stored filter presets for %d clusters in Redis", len(presets))

        with conn.cursor() as cur:
            cur.execute("SELECT user_session, cluster_id FROM user_clusters")
            assignments = cur.fetchall()

        pipe = redis_client.pipeline()
        for user_session, cluster_id in assignments:
            pipe.hset(f"user:{user_session}", "cluster_id", str(cluster_id))
        pipe.execute()
        logger.info("Synced cluster_id for %d sessions to Redis", len(assignments))
    except Exception as exc:
        logger.error("Failed to sync clusters to Redis: %s", exc)


def _clustering_job() -> None:
    """Recalculate baselines (if stale) then run K-means. Reschedules itself daily."""
    global _baselines
    try:
        conn = psycopg2.connect(**_pg_conn_params)
        try:
            if clustering.baselines_are_stale(conn):
                logger.info("Baselines are stale — recalculating (monthly job)")
                new_baselines = clustering.calculate_baselines(conn)
                if new_baselines:
                    _baselines = new_baselines
            elif not _baselines:
                _baselines = clustering.load_baselines(conn)
            clustering.run_kmeans(conn, _baselines)
            _sync_clusters_to_redis(conn)
        finally:
            conn.close()
    except Exception as exc:
        logger.error("Clustering job failed: %s", exc)
    finally:
        t = threading.Timer(86400, _clustering_job)
        t.daemon = True
        t.start()


# First run after 60 s (let the consumer warm up), then every 24 h
_initial_timer = threading.Timer(60, _clustering_job)
_initial_timer.daemon = True
_initial_timer.start()
logger.info("Clustering scheduler started (first run in 60 s, then every 24 h)")


# ---------------------------------------------------------------------------
# Redis helpers
# ---------------------------------------------------------------------------

def _build_empty_stats(user_id) -> dict:
    return {
        "total_events": 0,
        "event_count": 0,
        "dell_clicks": 0,
        "high_value_clicks": 0,
        "gaming_clicks": 0,
        "brand_distribution": {},
        "category_distribution": {},
        "category_interest": {},
        "total_product_value_viewed": 0,
        "high_value_products_viewed": 0,
        "user_id": user_id,
    }


def event_fingerprint(event: dict) -> str:
    """Return a deterministic fingerprint for an event."""
    event_id = event.get("event_id")
    if event_id:
        return str(event_id)
    key = f"{event.get('user_session')}:{event.get('event_type')}:{event.get('event_time')}:{event.get('product_id')}"
    return hashlib.sha256(key.encode()).hexdigest()


def is_duplicate(fingerprint: str) -> bool:
    """Return True if this event was already processed. Uses atomic SET NX."""
    dedup_key = f"processed:{fingerprint}"
    was_set = redis_client.set(dedup_key, "1", nx=True, ex=DEDUP_TTL_SECONDS)
    return was_set is None


def minute_bucket(timestamp_str: str) -> str:
    try:
        dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
    except Exception:
        dt = datetime.utcnow()
    return dt.strftime("%H:%M")


def update_user_stats_in_redis(user_session: str, event: dict, personas: set) -> None:
    """Incrementally update user stats in Redis, including weighted category interest."""
    try:
        redis_key = f"user:{user_session}"
        existing_raw = redis_client.hget(redis_key, "stats")
        stats = json.loads(existing_raw) if existing_raw else _build_empty_stats(event.get("user_id"))

        # Energy cost per event type (Joules).
        ENERGY_PER_EVENT_TYPE = {
            "page_load":    0.20,   # full page render: JS bundle, CSS, images
            "view":         0.05,   # product page navigation
            "button_press": 0.03,   # general UI click
            "cart":         0.04,   # add-to-cart action
            "buy":          0.04,   # purchase action
            "pagination":   0.05,   # paginate product list (partial re-render)
        }

        # CO2 emissions per event type (grams). Mirrors ENERGY_PER_EVENT_TYPE.
        CO2_PER_EVENT_TYPE = {
            "page_load":    0.0100,
            "view":         0.0025,
            "button_press": 0.0015,
            "cart":         0.0020,
            "buy":          0.0020,
            "pagination":   0.0010,
        }

        # Ensure fields added by energy tracking exist for older Redis entries
        if "category_interest" not in stats:
            stats["category_interest"] = {}
        if "energy_joules_total" not in stats:
            stats["energy_joules_total"] = 0
            stats["co2_grams_total"] = 0
            stats["recommendation_on_clicks"] = 0
            stats["recommendation_off_clicks"] = 0
            stats["sustainability_history"] = []

        event_type = event.get("event_type", "view")
        event_energy = ENERGY_PER_EVENT_TYPE.get(event_type, 0.03)
        event_co2 = CO2_PER_EVENT_TYPE.get(event_type, 0.0015)
        weight = EVENT_WEIGHTS.get(event_type, 1)

        stats["total_events"] += 1
        stats["event_count"] = stats["total_events"]

        # Only update product-specific stats when the event carries product data
        NON_PRODUCT_EVENT_TYPES = {"page_load", "pagination"}
        if event_type not in NON_PRODUCT_EVENT_TYPES and event.get("brand"):
            brand = event["brand"].lower()
            stats["brand_distribution"][brand] = stats["brand_distribution"].get(brand, 0) + 1
            if brand == "dell":
                stats["dell_clicks"] = stats.get("dell_clicks", 0) + 1

        if event_type not in NON_PRODUCT_EVENT_TYPES and event.get("category_code"):
            category = event["category_code"]
            stats["category_distribution"][category] = stats["category_distribution"].get(category, 0) + 1
            stats["category_interest"][category] = stats["category_interest"].get(category, 0) + weight

        price = event.get("price") or 0
        stats["total_product_value_viewed"] += price
        if price > 2000:
            stats["high_value_products_viewed"] += 1
            stats["high_value_clicks"] = stats.get("high_value_clicks", 0) + 1

        description = ((event.get("product_details") or {}).get("description") or "").lower()
        category_for_gaming = event.get("category_code") or ""
        if "gaming" in description or "gaming" in category_for_gaming.lower():
            stats["gaming_clicks"] = stats.get("gaming_clicks", 0) + 1

        recommendation = (event.get("recommendation") or "off").lower()
        if recommendation == "on":
            stats["recommendation_on_clicks"] = stats.get("recommendation_on_clicks", 0) + 1
        else:
            stats["recommendation_off_clicks"] = stats.get("recommendation_off_clicks", 0) + 1

        stats["energy_joules_total"] += event_energy
        stats["co2_grams_total"] += event_co2

        stats["average_product_price"] = (
            stats["total_product_value_viewed"] / stats["total_events"]
            if stats["total_events"] > 0 else 0
        )

        bucket = minute_bucket(event.get("event_time", ""))
        history = stats.get("sustainability_history", [])
        if history and history[-1]["time"] == bucket:
            history[-1]["energy"] = round(stats["energy_joules_total"], 4)
            history[-1]["co2"] = round(stats["co2_grams_total"], 4)
            history[-1]["total_events"] = stats["total_events"]
            history[-1]["recommendation_on_clicks"] = stats.get("recommendation_on_clicks", 0)
            history[-1]["recommendation_off_clicks"] = stats.get("recommendation_off_clicks", 0)
        else:
            history.append({
                "time": bucket,
                "energy": round(stats["energy_joules_total"], 4),
                "co2": round(stats["co2_grams_total"], 4),
                "total_events": stats["total_events"],
                "recommendation_on_clicks": stats.get("recommendation_on_clicks", 0),
                "recommendation_off_clicks": stats.get("recommendation_off_clicks", 0),
            })
        stats["sustainability_history"] = history[-40:]

        mapping = {
            "personas": json.dumps(list(personas)),
            "stats": json.dumps(stats),
            "last_updated": time.time(),
        }
        if event.get("user_id") is not None:
            mapping["user_id"] = str(event.get("user_id"))

        logger.info("Updating Prometheus metrics for session %s, energy=%.4f", user_session, stats["energy_joules_total"])

        # Log metrics with Prometheus
        system_energy_counter.inc(event_energy)
        system_carbon_counter.inc(event_energy * CO2_PER_JOULE)

        session_energy_joules.labels(user_session=user_session).set(
            stats["energy_joules_total"]
        )
        session_co2_grams.labels(user_session=user_session).set(
            stats["co2_grams_total"]
        )
        event_counter.labels(
            user_session=user_session,
            event_type=event_type
        ).inc()
        energy_histogram.observe(stats["energy_joules_total"])

        redis_client.hset(redis_key, mapping=mapping)

        logger.info(
            "Updated Redis for session %s: %d events, personas: %s",
            user_session, stats["total_events"], personas,
        )
    except Exception as exc:
        logger.error("Failed to update Redis for session %s: %s", user_session, exc)


def process_event_in_redis(event: dict) -> None:
    """Process a single event: update Redis stats and identify personas."""
    try:
        event_time_str = event.get("event_time")
        if event_time_str:
            try:
                event_time = datetime.fromisoformat(event_time_str.replace('Z', '+00:00'))
                latency_ms = (datetime.now(event_time.tzinfo) - event_time).total_seconds() * 1000
                logger.info("Event latency: %.2fms", latency_ms)
            except Exception:
                pass

        user_session = event.get("user_session")
        if not user_session:
            logger.warning("Event missing user_session, skipping")
            return

        rules_engine.add_event(event)
        update_user_stats_in_redis(user_session, event, set())

        updated_raw = redis_client.hget(f"user:{user_session}", "stats")
        user_stats = json.loads(updated_raw) if updated_raw else {}
        personas = rules_engine.identify_personas(user_stats)

        redis_client.hset(f"user:{user_session}", "personas", json.dumps(list(personas)))

        if personas:
            logger.info("Session %s: personas %s", user_session, personas)

    except Exception as exc:
        logger.error("Error processing event in Redis: %s", exc)


# ---------------------------------------------------------------------------
# Batch processing
# ---------------------------------------------------------------------------

def _pg_reconnect() -> None:
    """Reconnect the global pg_conn if it has been closed or lost."""
    global pg_conn
    try:
        if pg_conn and not pg_conn.closed:
            return
    except Exception:
        pass
    logger.warning("PostgreSQL connection lost — reconnecting...")
    for attempt in range(1, 6):
        try:
            pg_conn = psycopg2.connect(
                dbname=postgres_db,
                user=postgres_user,
                password=postgres_password,
                host=postgres_host,
            )
            init_schema(pg_conn)
            logger.info("PostgreSQL reconnected")
            return
        except Exception as exc:
            logger.error("PG reconnect attempt %d/5 failed: %s", attempt, exc)
            time.sleep(3)
    logger.error("Could not reconnect to PostgreSQL — skipping PG writes for this batch")


def _assign_predicted_clusters(sessions: list) -> None:
    """For sessions not yet in user_clusters, predict cluster via the in-memory K-means model."""
    if not sessions or not _baselines:
        return
    try:
        conn = psycopg2.connect(**_pg_conn_params)
        try:
            with conn.cursor() as cur:
                # * Find which sessions already have a cluster assignment
                cur.execute(
                    "SELECT user_session FROM user_clusters WHERE user_session = ANY(%s)",
                    (sessions,),
                )
                already_clustered = {row[0] for row in cur.fetchall()}
                new_sessions = [s for s in sessions if s not in already_clustered]
                if not new_sessions:
                    return

                # * Load features only for sessions that have crossed the event threshold.
                # * Below MIN_EVENTS_FOR_CLUSTERING the feature vector is too sparse and
                # * cold-start users all collapse into the same cluster.
                cols_sql = ", ".join(["user_session"] + clustering.CLUSTER_FEATURES)
                cur.execute(
                    f"SELECT {cols_sql} FROM user_features "
                    f"WHERE user_session = ANY(%s) AND total_events >= %s",
                    (new_sessions, MIN_EVENTS_FOR_CLUSTERING),
                )
                rows = cur.fetchall()

            if not rows:
                return

            inserts = []
            for row in rows:
                session = row[0]
                features = {
                    clustering.CLUSTER_FEATURES[i]: row[i + 1]
                    for i in range(len(clustering.CLUSTER_FEATURES))
                }
                cluster_id = clustering.predict_cluster(features, _baselines)
                if cluster_id is not None:
                    inserts.append((session, cluster_id))

            if inserts:
                with conn.cursor() as cur:
                    cur.executemany(
                        "INSERT INTO user_clusters (user_session, cluster_id, pc1, pc2) "
                        "VALUES (%s, %s, 0.0, 0.0) "
                        "ON CONFLICT (user_session) DO NOTHING",
                        inserts,
                    )
                conn.commit()
                # * Also cache cluster_id in Redis for fast API access
                for session, cluster_id in inserts:
                    try:
                        redis_client.hset(f"user:{session}", "cluster_id", str(cluster_id))
                    except Exception:
                        pass
                logger.info(
                    "Predicted and assigned clusters for %d new sessions", len(inserts)
                )
        finally:
            conn.close()
    except Exception as exc:
        logger.error("Failed to assign predicted clusters: %s", exc)


def flush_batch(batch: list) -> None:
    """Process a full batch: update Redis per event, then bulk-write to PostgreSQL."""
    if not batch:
        return

    logger.info("Flushing batch of %d events", len(batch))

    for event in batch:
        process_event_in_redis(event)

    _pg_reconnect()
    try:
        insert_raw_events(pg_conn, batch)
        upsert_user_features(pg_conn, batch)
    except Exception as exc:
        logger.error("PostgreSQL batch write failed: %s", exc)
        try:
            pg_conn.rollback()
        except Exception:
            pass
        return

    # * Predict cluster for any new sessions in this batch
    sessions = list({e["user_session"] for e in batch if e.get("user_session")})
    _assign_predicted_clusters(sessions)


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main():
    """Main consumer loop with timeout-based batching."""
    logger.info("Rules engine started — listening for events (batch=%d, timeout=%ds, inactivity=%ds)...",
                BATCH_SIZE, BATCH_TIMEOUT_SECS, INACTIVITY_FLUSH_SECS)

    batch: list = []
    last_flush = time.time()
    last_event_time = time.time()
    total_processed = 0

    try:
        while True:
            # Poll with a short timeout so we can detect inactivity promptly
            records = consumer.poll(timeout_ms=500, max_records=BATCH_SIZE)

            got_events = False
            for messages in records.values():
                for message in messages:
                    event = message.value
                    fingerprint = event_fingerprint(event)
                    if is_duplicate(fingerprint):
                        logger.info("Skipping duplicate event %s", fingerprint)
                        continue
                    batch.append(event)
                    got_events = True

            if got_events:
                last_event_time = time.time()

            now = time.time()
            batch_ready = len(batch) >= BATCH_SIZE
            timeout_reached = (now - last_flush) >= BATCH_TIMEOUT_SECS and len(batch) > 0
            inactivity_flush = (now - last_event_time) >= INACTIVITY_FLUSH_SECS and len(batch) > 0

            if batch_ready or timeout_reached or inactivity_flush:
                flush_batch(batch)
                total_processed += len(batch)
                batch = []
                last_flush = now
                consumer.commit()
                logger.info("Total events processed so far: %d", total_processed)

    except KeyboardInterrupt:
        logger.info("Shutting down — flushing remaining %d events...", len(batch))
        flush_batch(batch)
    except Exception as exc:
        logger.error("Fatal error in consumer loop: %s", exc)
        raise
    finally:
        flush_batch(batch)
        consumer.close()
        redis_client.close()
        if pg_conn:
            pg_conn.close()
        logger.info("Rules engine stopped")


if __name__ == "__main__":
    main()
