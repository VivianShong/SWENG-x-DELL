"""PostgreSQL helpers: schema init, raw event storage, and user feature upserts.

user_features is a strictly flat, numerical matrix — one row per user_session,
one column per category interest score + one column per category event-type count +
behavioural columns.  No JSON, no arrays, no text.

Known category_codes (from frontend/public/data/items.json):
    electronics.accessories
    electronics.desktop
    electronics.laptop
    electronics.monitor
    electronics.server
    electronics.workstation

Known product_categories (top-level grouping):
    consumer, business, gaming, enterprise

Column naming convention (category_code columns):
    interest_<slug>          — weighted interest score (view*1 + cart*5 + purchase*10)
    view_<slug>              — raw view count
    cart_<slug>              — raw cart count
    purchase_<slug>          — raw purchase count
    where <slug> = category_code with '.' replaced by '_'

Column naming convention (product_category columns):
    pc_interest_<category>   — weighted interest score per product category
    pc_view_<category>       — raw view count per product category
    pc_cart_<category>       — raw cart count per product category
    pc_purchase_<category>   — raw purchase count per product category

Aggregated (session-level) columns:
    total_events             — total number of events
    total_view_events        — total view events
    total_cart_events        — total cart events
    total_purchase_events    — total purchase events
    dell_click_count         — events where brand == 'dell'
    high_value_click_count   — events where price > 2000
    gaming_click_count       — events whose product_details.description contains 'gaming'
    avg_price                — mean price across all events in this session
"""

import json
import logging

logger = logging.getLogger(__name__)

EVENT_WEIGHTS = {"view": 1, "cart": 5, "purchase": 10, "buy": 10}

# ---------------------------------------------------------------------------
# Canonical category lists — extend here when new categories are added
# ---------------------------------------------------------------------------
KNOWN_CATEGORIES: list[str] = [
    "electronics.accessories",
    "electronics.desktop",
    "electronics.laptop",
    "electronics.monitor",
    "electronics.server",
    "electronics.workstation",
]

KNOWN_PRODUCT_CATEGORIES: list[str] = [
    "consumer",
    "business",
    "gaming",
    "enterprise",
]

# SQL column name for a category code
def _slug(category_code: str) -> str:
    return category_code.replace(".", "_").replace("-", "_")


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

def _category_columns_ddl() -> str:
    """Generate DDL fragments for every known category_code."""
    lines = []
    for cat in KNOWN_CATEGORIES:
        s = _slug(cat)
        lines += [
            f"    interest_{s}     NUMERIC(12,2) NOT NULL DEFAULT 0,",
            f"    view_{s}         INTEGER       NOT NULL DEFAULT 0,",
            f"    cart_{s}         INTEGER       NOT NULL DEFAULT 0,",
            f"    purchase_{s}     INTEGER       NOT NULL DEFAULT 0,",
        ]
    return "\n".join(lines)


def _product_category_columns_ddl() -> str:
    """Generate DDL fragments for every known product_category."""
    lines = []
    for pc in KNOWN_PRODUCT_CATEGORIES:
        lines += [
            f"    pc_interest_{pc}  NUMERIC(12,2) NOT NULL DEFAULT 0,",
            f"    pc_view_{pc}      INTEGER       NOT NULL DEFAULT 0,",
            f"    pc_cart_{pc}      INTEGER       NOT NULL DEFAULT 0,",
            f"    pc_purchase_{pc}  INTEGER       NOT NULL DEFAULT 0,",
        ]
    return "\n".join(lines)


_SCHEMA_SQL = f"""
CREATE TABLE IF NOT EXISTS recommendation_rules (
    rule_name   VARCHAR(100)  NOT NULL PRIMARY KEY,
    value       NUMERIC(12,4) NOT NULL,
    description TEXT,
    updated_at  TIMESTAMPTZ   DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS feature_baselines (
    feature_name  VARCHAR(100)  NOT NULL PRIMARY KEY,
    p99_value     NUMERIC(20,6) NOT NULL,
    calculated_at TIMESTAMPTZ   DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS user_clusters (
    user_session  VARCHAR(255) NOT NULL PRIMARY KEY,
    cluster_id    INTEGER      NOT NULL,
    pc1           NUMERIC(10,6),
    pc2           NUMERIC(10,6),
    clustered_at  TIMESTAMPTZ  DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw_events (
    id               SERIAL PRIMARY KEY,
    event_time       TIMESTAMPTZ  NOT NULL,
    event_type       VARCHAR(50)  NOT NULL,
    user_id          BIGINT       NOT NULL,
    user_session     VARCHAR(255) NOT NULL,
    product_id       INTEGER,
    brand            VARCHAR(100),
    price            NUMERIC(10,2),
    category_code    VARCHAR(255),
    product_category VARCHAR(100),
    product_name     TEXT,
    raw_payload      JSONB        NOT NULL,
    ingested_at      TIMESTAMPTZ  DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS user_features (
    user_session              VARCHAR(255) NOT NULL PRIMARY KEY,
    user_id                   BIGINT       NOT NULL,
    total_events              INTEGER      NOT NULL DEFAULT 0,
    total_view_events         INTEGER      NOT NULL DEFAULT 0,
    total_cart_events         INTEGER      NOT NULL DEFAULT 0,
    total_purchase_events     INTEGER      NOT NULL DEFAULT 0,
    dell_click_count          INTEGER      NOT NULL DEFAULT 0,
    high_value_click_count    INTEGER      NOT NULL DEFAULT 0,
    gaming_click_count        INTEGER      NOT NULL DEFAULT 0,
    avg_price                 NUMERIC(12,4) NOT NULL DEFAULT 0,
    total_price               NUMERIC(14,2) NOT NULL DEFAULT 0,
{_category_columns_ddl()}
{_product_category_columns_ddl()}
    last_updated              TIMESTAMPTZ  DEFAULT NOW()
);
"""


def _user_features_needs_migration(conn) -> bool:
    """Return True if user_features exists but lacks the new flat columns."""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT 1 FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name   = 'user_features'
              AND column_name  = 'total_events'
        """)
        return cur.fetchone() is None


def init_schema(conn) -> None:
    """Create tables if they don't exist; migrate user_features if schema is stale."""
    if _user_features_needs_migration(conn):
        logger.warning("user_features has old schema — dropping and recreating")
        with conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS user_features")
        conn.commit()

    with conn.cursor() as cur:
        cur.execute(_SCHEMA_SQL)
        # Add pc1/pc2 to user_clusters if migrating from an older schema
        cur.execute("""
            ALTER TABLE user_clusters
                ADD COLUMN IF NOT EXISTS pc1 NUMERIC(10,6),
                ADD COLUMN IF NOT EXISTS pc2 NUMERIC(10,6)
        """)
        # Add product_category to raw_events if migrating from an older schema
        cur.execute("""
            ALTER TABLE raw_events
                ADD COLUMN IF NOT EXISTS product_category VARCHAR(100)
        """)
        # Add product_category columns to user_features if migrating from an older schema
        for _pc in KNOWN_PRODUCT_CATEGORIES:
            cur.execute(f"""
                ALTER TABLE user_features
                    ADD COLUMN IF NOT EXISTS pc_interest_{_pc}  NUMERIC(12,2) NOT NULL DEFAULT 0,
                    ADD COLUMN IF NOT EXISTS pc_view_{_pc}      INTEGER       NOT NULL DEFAULT 0,
                    ADD COLUMN IF NOT EXISTS pc_cart_{_pc}      INTEGER       NOT NULL DEFAULT 0,
                    ADD COLUMN IF NOT EXISTS pc_purchase_{_pc}  INTEGER       NOT NULL DEFAULT 0
            """)
        # Seed recommendation_rules with defaults (no-op if rows already exist)
        cur.execute("""
            INSERT INTO recommendation_rules (rule_name, value, description) VALUES
                ('dell_affinity_threshold',   0.3,    'Minimum Dell click share (0–1) to boost brand to Dell'),
                ('high_price_threshold',      2000.0, 'avg_price above this (€) → sort by price descending'),
                ('low_price_threshold',       500.0,  'avg_price below this (€) → sort by price ascending'),
                ('gaming_affinity_threshold', 0.4,    'Minimum gaming click share (0–1) to classify cluster as gaming'),
                ('business_price_threshold',  1200.0, 'avg_price above this (€) classifies laptop/monitor clusters as business rather than consumer')
            ON CONFLICT (rule_name) DO NOTHING
        """)
    conn.commit()
    logger.info("PostgreSQL schema initialised")


# ---------------------------------------------------------------------------
# Recommendation rules
# ---------------------------------------------------------------------------

def load_recommendation_rules(conn) -> dict:
    """Return {rule_name: float} for all rows in recommendation_rules."""
    with conn.cursor() as cur:
        cur.execute("SELECT rule_name, value FROM recommendation_rules")
        return {name: float(val) for name, val in cur.fetchall()}


# ---------------------------------------------------------------------------
# Raw events
# ---------------------------------------------------------------------------

def insert_raw_events(conn, events: list) -> None:
    """Bulk-insert a batch of raw events."""
    if not events:
        return

    rows = []
    for event in events:
        product_details = event.get("product_details") or {}
        # product_category can be top-level or inside product_details.category
        product_category = (
            event.get("product_category")
            or product_details.get("category")
        )
        rows.append((
            event.get("event_time"),
            event.get("event_type", "unknown"),
            event.get("user_id"),
            event.get("user_session"),
            event.get("product_id"),
            event.get("brand"),
            event.get("price"),
            event.get("category_code"),
            product_category,
            product_details.get("name"),
            json.dumps(event),
        ))

    sql = """
        INSERT INTO raw_events
            (event_time, event_type, user_id, user_session,
             product_id, brand, price, category_code, product_category, product_name, raw_payload)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    with conn.cursor() as cur:
        cur.executemany(sql, rows)
    conn.commit()
    logger.info("Inserted %d raw events into PostgreSQL", len(events))


# ---------------------------------------------------------------------------
# User features (flat numerical matrix)
# ---------------------------------------------------------------------------

def _empty_agg(user_id) -> dict:
    agg = {
        "user_id": user_id,
        "total_events": 0,
        "total_view_events": 0,
        "total_cart_events": 0,
        "total_purchase_events": 0,
        "dell_click_count": 0,
        "high_value_click_count": 0,
        "gaming_click_count": 0,
        "total_price": 0.0,
    }
    for cat in KNOWN_CATEGORIES:
        s = _slug(cat)
        agg[f"interest_{s}"] = 0.0
        agg[f"view_{s}"] = 0
        agg[f"cart_{s}"] = 0
        agg[f"purchase_{s}"] = 0
    for pc in KNOWN_PRODUCT_CATEGORIES:
        agg[f"pc_interest_{pc}"] = 0.0
        agg[f"pc_view_{pc}"] = 0
        agg[f"pc_cart_{pc}"] = 0
        agg[f"pc_purchase_{pc}"] = 0
    return agg


def upsert_user_features(conn, events: list) -> None:
    """Aggregate events into the flat user_features matrix and upsert by user_session."""
    if not events:
        return

    # Aggregate per user_session
    sessions: dict[str, dict] = {}

    for event in events:
        session = event.get("user_session")
        if not session:
            continue

        if session not in sessions:
            sessions[session] = _empty_agg(event.get("user_id"))

        agg = sessions[session]
        agg["user_id"] = event.get("user_id")  # keep latest

        event_type = event.get("event_type", "view")
        weight = EVENT_WEIGHTS.get(event_type, 1)
        price = float(event.get("price") or 0)
        brand = (event.get("brand") or "").lower()
        category = event.get("category_code") or ""
        description = (event.get("product_details") or {}).get("description", "").lower()

        # Exclude non-product interaction events from clustering features so that
        # page_load / pagination counts don't skew total_events or avg_price.
        NON_PRODUCT_EVENT_TYPES = {"page_load", "pagination"}
        if event_type not in NON_PRODUCT_EVENT_TYPES:
            agg["total_events"] += 1
            agg["total_price"] += price

        is_purchase = event_type in ("purchase", "buy")

        if event_type == "view":
            agg["total_view_events"] += 1
        elif event_type == "cart":
            agg["total_cart_events"] += 1
        elif is_purchase:
            agg["total_purchase_events"] += 1

        if brand == "dell":
            agg["dell_click_count"] += 1
        if price > 2000:
            agg["high_value_click_count"] += 1
        if "gaming" in description or "gaming" in category.lower():
            agg["gaming_click_count"] += 1

        if category in KNOWN_CATEGORIES:
            s = _slug(category)
            agg[f"interest_{s}"] += weight
            if event_type == "view":
                agg[f"view_{s}"] += 1
            elif event_type == "cart":
                agg[f"cart_{s}"] += 1
            elif is_purchase:
                agg[f"purchase_{s}"] += 1

        product_category = event.get("product_category") or ""
        if product_category in KNOWN_PRODUCT_CATEGORIES:
            agg[f"pc_interest_{product_category}"] += weight
            if event_type == "view":
                agg[f"pc_view_{product_category}"] += 1
            elif event_type == "cart":
                agg[f"pc_cart_{product_category}"] += 1
            elif is_purchase:
                agg[f"pc_purchase_{product_category}"] += 1

    if not sessions:
        return

    # Build column lists dynamically from known categories
    cat_interest_cols = [f"interest_{_slug(c)}" for c in KNOWN_CATEGORIES]
    cat_view_cols     = [f"view_{_slug(c)}"     for c in KNOWN_CATEGORIES]
    cat_cart_cols     = [f"cart_{_slug(c)}"     for c in KNOWN_CATEGORIES]
    cat_purchase_cols = [f"purchase_{_slug(c)}" for c in KNOWN_CATEGORIES]
    cat_cols = cat_interest_cols + cat_view_cols + cat_cart_cols + cat_purchase_cols

    pc_interest_cols = [f"pc_interest_{pc}" for pc in KNOWN_PRODUCT_CATEGORIES]
    pc_view_cols     = [f"pc_view_{pc}"     for pc in KNOWN_PRODUCT_CATEGORIES]
    pc_cart_cols     = [f"pc_cart_{pc}"     for pc in KNOWN_PRODUCT_CATEGORIES]
    pc_purchase_cols = [f"pc_purchase_{pc}" for pc in KNOWN_PRODUCT_CATEGORIES]
    pc_cols = pc_interest_cols + pc_view_cols + pc_cart_cols + pc_purchase_cols

    base_cols = [
        "user_session", "user_id",
        "total_events", "total_view_events", "total_cart_events", "total_purchase_events",
        "dell_click_count", "high_value_click_count", "gaming_click_count",
        "total_price",
    ]
    all_cols = base_cols + cat_cols + pc_cols

    # ON CONFLICT: increment every numerical column
    update_fragments = [
        "user_id = EXCLUDED.user_id",
        "total_events          = user_features.total_events          + EXCLUDED.total_events",
        "total_view_events     = user_features.total_view_events     + EXCLUDED.total_view_events",
        "total_cart_events     = user_features.total_cart_events     + EXCLUDED.total_cart_events",
        "total_purchase_events = user_features.total_purchase_events + EXCLUDED.total_purchase_events",
        "dell_click_count      = user_features.dell_click_count      + EXCLUDED.dell_click_count",
        "high_value_click_count= user_features.high_value_click_count+ EXCLUDED.high_value_click_count",
        "gaming_click_count    = user_features.gaming_click_count    + EXCLUDED.gaming_click_count",
        "total_price           = user_features.total_price           + EXCLUDED.total_price",
        # avg_price recomputed from running totals (COALESCE guards against 0/0 → NULL)
        "avg_price = COALESCE((user_features.total_price + EXCLUDED.total_price)"
        " / NULLIF(user_features.total_events + EXCLUDED.total_events, 0), 0)",
        "last_updated = NOW()",
    ]
    for col in cat_cols + pc_cols:
        update_fragments.append(
            f"{col} = user_features.{col} + EXCLUDED.{col}"
        )

    cols_sql    = ", ".join(all_cols) + ", avg_price"
    values_sql  = ", ".join(["%s"] * len(all_cols)) + ", %s"
    update_sql  = ",\n            ".join(update_fragments)

    sql = f"""
        INSERT INTO user_features ({cols_sql}, last_updated)
        VALUES ({values_sql}, NOW())
        ON CONFLICT (user_session) DO UPDATE SET
            {update_sql}
    """

    rows = []
    for session, agg in sessions.items():
        avg_price = agg["total_price"] / agg["total_events"] if agg["total_events"] else 0.0
        row = [session, agg["user_id"],
               agg["total_events"], agg["total_view_events"],
               agg["total_cart_events"], agg["total_purchase_events"],
               agg["dell_click_count"], agg["high_value_click_count"],
               agg["gaming_click_count"], agg["total_price"]]
        for col in cat_cols + pc_cols:
            row.append(agg[col])
        row.append(avg_price)  # for INSERT avg_price value
        rows.append(row)

    with conn.cursor() as cur:
        cur.executemany(sql, rows)
    conn.commit()
    logger.info("Upserted user_features for %d sessions", len(rows))
