"""Tests for Redis and PostgreSQL persistence layer.

Redis tests verify the basic key/hash operations used by the engine.
PostgreSQL tests cover engine/db.py: schema init, raw event insertion,
and the flat user_features matrix upserts.

The PostgreSQL tests are skipped automatically when no Postgres instance
is reachable at localhost:5433 (requires Docker with port 5433 exposed,
or a local Postgres install).

Run with:
    python -m pytest tests/test_db.py -v
"""

import os
import time
import unittest

import psycopg2
import pytest
import redis

from db import KNOWN_CATEGORIES, _slug, init_schema, insert_raw_events, upsert_user_features


# ---------------------------------------------------------------------------
# Availability checks
# ---------------------------------------------------------------------------

def _pg_available() -> bool:
    try:
        conn = psycopg2.connect(
            dbname=os.getenv("POSTGRES_DB", "postgres"),
            user=os.getenv("POSTGRES_USER", "postgres"),
            password=os.getenv("POSTGRES_PASSWORD") or None,
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5433")),
            connect_timeout=2,
        )
        conn.close()
        return True
    except Exception:
        return False


requires_postgres = pytest.mark.skipif(
    not _pg_available(),
    reason="PostgreSQL not reachable at localhost:5433 — start Docker stack first"
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_event(
    user_session="test-session",
    user_id=111,
    event_type="view",
    category_code="electronics.laptop",
    price=999.99,
    brand="dell",
) -> dict:
    return {
        "event_type": event_type,
        "user_id": user_id,
        "user_session": user_session,
        "event_time": "2026-03-04T10:00:00.000Z",
        "product_id": 1,
        "brand": brand,
        "price": price,
        "category_code": category_code,
        "product_details": {"name": "Test Product", "description": "A test product"},
    }


def _pg_connect():
    return psycopg2.connect(
        dbname=os.getenv("POSTGRES_DB", "postgres"),
        user=os.getenv("POSTGRES_USER", "postgres"),
        password=os.getenv("POSTGRES_PASSWORD") or None,
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5433")),
    )


# ---------------------------------------------------------------------------
# Redis tests
# ---------------------------------------------------------------------------

class TestRedisDB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        host = os.getenv("REDIS_HOST", "localhost")
        password = os.getenv("REDIS_PASSWORD") or None
        port = int(os.getenv("REDIS_PORT") or os.getenv("REDIS_PORT_HOST", "6379"))
        cls.redis_server = redis.Redis(
            host=host, password=password, port=port, decode_responses=True
        )
        for attempt in range(1, 6):
            try:
                if cls.redis_server.ping():
                    return
            except Exception as exc:
                print(f"Redis connection attempt {attempt}/5 failed: {exc}")
                time.sleep(1)
        raise RuntimeError("Could not connect to Redis server!")

    def test_db_insertion_and_fetch(self):
        self.redis_server.hset("test", mapping={"foo": "bar"})
        self.assertEqual(self.redis_server.hget("test", "foo"), "bar")

    def test_db_delete(self):
        self.redis_server.hset("test", mapping={"foo": "bar"})
        self.assertEqual(self.redis_server.hget("test", "foo"), "bar")
        self.redis_server.hdel("test", "foo")
        self.assertIsNone(self.redis_server.hget("test", "foo"))


# ---------------------------------------------------------------------------
# PostgreSQL / db.py tests
# ---------------------------------------------------------------------------

@requires_postgres
class TestPostgresDB(unittest.TestCase):
    """Unit tests for engine/db.py against a live PostgreSQL instance."""

    @classmethod
    def setUpClass(cls):
        cls.conn = _pg_connect()
        init_schema(cls.conn)

    @classmethod
    def tearDownClass(cls):
        if cls.conn:
            cls.conn.close()

    def setUp(self):
        """Remove any leftover pytest- rows before each test."""
        # Rollback any aborted transaction from a previous test failure
        if self.conn.status != 1:  # 1 = STATUS_READY
            self.conn.rollback()
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM raw_events WHERE user_session LIKE 'pytest-%'")
            cur.execute("DELETE FROM user_features WHERE user_session LIKE 'pytest-%'")
        self.conn.commit()

    # --- Schema ---

    def test_tables_exist(self):
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_name IN ('raw_events', 'user_features')
            """)
            names = {row[0] for row in cur.fetchall()}
        self.assertIn("raw_events", names)
        self.assertIn("user_features", names)

    def test_user_features_has_all_category_columns(self):
        """Every known category must have 4 numerical columns in user_features."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'user_features'
            """)
            cols = {row[0] for row in cur.fetchall()}
        for cat in KNOWN_CATEGORIES:
            s = _slug(cat)
            self.assertIn(f"interest_{s}", cols, f"Missing interest column for {cat}")
            self.assertIn(f"view_{s}",     cols, f"Missing view column for {cat}")
            self.assertIn(f"cart_{s}",     cols, f"Missing cart column for {cat}")
            self.assertIn(f"purchase_{s}", cols, f"Missing purchase column for {cat}")

    def test_user_features_has_no_json_columns(self):
        """user_features must contain no JSON/JSONB/ARRAY columns (k-means requirement)."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT column_name, data_type FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'user_features'
            """)
            bad = [
                (col, dt) for col, dt in cur.fetchall()
                if dt in ("json", "jsonb", "ARRAY", "text", "character varying")
                and col != "user_session"  # PK is VARCHAR by necessity
            ]
        self.assertEqual(bad, [], f"Non-numeric columns found: {bad}")

    # --- raw_events ---

    def test_insert_single_raw_event(self):
        event = _make_event(user_session="pytest-single")
        insert_raw_events(self.conn, [event])

        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT event_type, brand, price FROM raw_events WHERE user_session = %s",
                ("pytest-single",),
            )
            row = cur.fetchone()

        self.assertIsNotNone(row)
        self.assertEqual(row[0], "view")
        self.assertEqual(row[1], "dell")
        self.assertAlmostEqual(float(row[2]), 999.99, places=2)

    def test_insert_batch_raw_events(self):
        events = [
            _make_event(user_session="pytest-batch", event_type="view"),
            _make_event(user_session="pytest-batch", event_type="cart"),
            _make_event(user_session="pytest-batch", event_type="purchase"),
        ]
        insert_raw_events(self.conn, events)

        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM raw_events WHERE user_session = %s",
                ("pytest-batch",),
            )
            count = cur.fetchone()[0]

        self.assertEqual(count, 3)

    def test_raw_event_stores_full_payload(self):
        event = _make_event(user_session="pytest-payload")
        insert_raw_events(self.conn, [event])

        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT raw_payload FROM raw_events WHERE user_session = %s",
                ("pytest-payload",),
            )
            payload = cur.fetchone()[0]

        self.assertEqual(payload["event_type"], "view")
        self.assertEqual(payload["brand"], "dell")

    def test_insert_empty_batch_is_noop(self):
        before = self._count_raw("pytest-empty")
        insert_raw_events(self.conn, [])
        after = self._count_raw("pytest-empty")
        self.assertEqual(before, after)

    # --- user_features flat matrix ---

    def _get_row(self, session: str) -> dict:
        """Return the user_features row for session as a dict, or fail the test."""
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM user_features WHERE user_session = %s", (session,)
            )
            row = cur.fetchone()
            col_names = [desc[0] for desc in cur.description]
        self.assertIsNotNone(row, f"No user_features row for session '{session}'")
        return dict(zip(col_names, row))

    def test_one_row_per_session(self):
        """Two events for the same session must produce exactly one row."""
        events = [
            _make_event(user_session="pytest-onerow", event_type="view",
                        category_code="electronics.laptop"),
            _make_event(user_session="pytest-onerow", event_type="cart",
                        category_code="electronics.monitor"),
        ]
        upsert_user_features(self.conn, events)

        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM user_features WHERE user_session = %s",
                ("pytest-onerow",),
            )
            count = cur.fetchone()[0]
        self.assertEqual(count, 1)

    def test_view_contributes_weight_1(self):
        event = _make_event(user_session="pytest-weight-view", event_type="view",
                            category_code="electronics.laptop")
        upsert_user_features(self.conn, [event])

        row = self._get_row("pytest-weight-view")
        self.assertAlmostEqual(float(row["interest_electronics_laptop"]), 1.0)
        self.assertEqual(row["view_electronics_laptop"], 1)
        self.assertEqual(row["cart_electronics_laptop"], 0)
        self.assertEqual(row["purchase_electronics_laptop"], 0)
        self.assertEqual(row["total_events"], 1)
        self.assertEqual(row["total_view_events"], 1)

    def test_cart_contributes_weight_5(self):
        event = _make_event(user_session="pytest-weight-cart", event_type="cart",
                            category_code="electronics.monitor")
        upsert_user_features(self.conn, [event])

        row = self._get_row("pytest-weight-cart")
        self.assertAlmostEqual(float(row["interest_electronics_monitor"]), 5.0)
        self.assertEqual(row["cart_electronics_monitor"], 1)
        self.assertEqual(row["total_cart_events"], 1)

    def test_purchase_contributes_weight_10(self):
        event = _make_event(user_session="pytest-weight-purchase", event_type="purchase",
                            category_code="electronics.desktop")
        upsert_user_features(self.conn, [event])

        row = self._get_row("pytest-weight-purchase")
        self.assertAlmostEqual(float(row["interest_electronics_desktop"]), 10.0)
        self.assertEqual(row["purchase_electronics_desktop"], 1)
        self.assertEqual(row["total_purchase_events"], 1)

    def test_buy_alias_contributes_weight_10(self):
        """'buy' (mock data event type) must be treated identically to 'purchase'."""
        event = _make_event(user_session="pytest-weight-buy", event_type="buy",
                            category_code="electronics.desktop")
        upsert_user_features(self.conn, [event])

        row = self._get_row("pytest-weight-buy")
        self.assertAlmostEqual(float(row["interest_electronics_desktop"]), 10.0)
        self.assertEqual(row["purchase_electronics_desktop"], 1)
        self.assertEqual(row["total_purchase_events"], 1)

    def test_mixed_events_accumulate_score(self):
        """view(1) + cart(5) + purchase(10) = 16 for the same category."""
        events = [
            _make_event(user_session="pytest-mixed", event_type="view",
                        category_code="electronics.laptop"),
            _make_event(user_session="pytest-mixed", event_type="cart",
                        category_code="electronics.laptop"),
            _make_event(user_session="pytest-mixed", event_type="purchase",
                        category_code="electronics.laptop"),
        ]
        upsert_user_features(self.conn, events)

        row = self._get_row("pytest-mixed")
        self.assertAlmostEqual(float(row["interest_electronics_laptop"]), 16.0)
        self.assertEqual(row["view_electronics_laptop"], 1)
        self.assertEqual(row["cart_electronics_laptop"], 1)
        self.assertEqual(row["purchase_electronics_laptop"], 1)
        self.assertEqual(row["total_events"], 3)

    def test_different_categories_in_same_row(self):
        """Different categories for the same session land in the same row."""
        events = [
            _make_event(user_session="pytest-multicol", event_type="view",
                        category_code="electronics.laptop"),
            _make_event(user_session="pytest-multicol", event_type="purchase",
                        category_code="electronics.monitor"),
        ]
        upsert_user_features(self.conn, events)

        row = self._get_row("pytest-multicol")
        self.assertAlmostEqual(float(row["interest_electronics_laptop"]), 1.0)
        self.assertAlmostEqual(float(row["interest_electronics_monitor"]), 10.0)
        self.assertAlmostEqual(float(row["interest_electronics_desktop"]), 0.0)
        self.assertEqual(row["total_events"], 2)

    def test_upsert_accumulates_across_batches(self):
        """Score increases correctly when the same session is upserted in two batches."""
        session = "pytest-upsert-acc"
        upsert_user_features(self.conn, [
            _make_event(user_session=session, event_type="view",
                        category_code="electronics.laptop"),
        ])
        upsert_user_features(self.conn, [
            _make_event(user_session=session, event_type="cart",
                        category_code="electronics.laptop"),
        ])

        row = self._get_row(session)
        self.assertAlmostEqual(float(row["interest_electronics_laptop"]), 6.0)  # 1+5
        self.assertEqual(row["view_electronics_laptop"], 1)
        self.assertEqual(row["cart_electronics_laptop"], 1)
        self.assertEqual(row["total_events"], 2)

    def test_different_sessions_are_separate_rows(self):
        events = [
            _make_event(user_session="pytest-sess-a", event_type="purchase",
                        category_code="electronics.laptop"),
            _make_event(user_session="pytest-sess-b", event_type="view",
                        category_code="electronics.laptop"),
        ]
        upsert_user_features(self.conn, events)

        row_a = self._get_row("pytest-sess-a")
        row_b = self._get_row("pytest-sess-b")
        self.assertAlmostEqual(float(row_a["interest_electronics_laptop"]), 10.0)
        self.assertAlmostEqual(float(row_b["interest_electronics_laptop"]), 1.0)

    def test_aggregated_columns(self):
        """dell_click_count, high_value_click_count, avg_price are populated."""
        events = [
            _make_event(user_session="pytest-agg", event_type="view",
                        category_code="electronics.laptop", price=2500.0, brand="dell"),
            _make_event(user_session="pytest-agg", event_type="view",
                        category_code="electronics.laptop", price=500.0, brand="dell"),
        ]
        upsert_user_features(self.conn, events)

        row = self._get_row("pytest-agg")
        self.assertEqual(row["dell_click_count"], 2)
        self.assertEqual(row["high_value_click_count"], 1)  # only price > 2000
        self.assertAlmostEqual(float(row["avg_price"]), 1500.0, places=1)

    def test_upsert_empty_batch_is_noop(self):
        upsert_user_features(self.conn, [])  # must not raise

    # --- helpers ---

    def _count_raw(self, session: str) -> int:
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM raw_events WHERE user_session = %s", (session,)
            )
            return cur.fetchone()[0]


if __name__ == "__main__":
    unittest.main()
