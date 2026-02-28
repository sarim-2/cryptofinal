"""
load.py — Batch INSERT transformed records into PostgreSQL (snapshot mode).
"""

import logging
from datetime import datetime

import psycopg2.extras

from database import get_cursor

logger = logging.getLogger(__name__)

# Design: Each ETL run appends a new timestamped snapshot row per coin.
# This builds historical trend data over time. The dashboard uses
# DISTINCT ON (coin_id) ORDER BY extracted_at DESC to get the latest values.
# If you prefer in-place updates, add UNIQUE(coin_id) to the table and use:
#   ON CONFLICT (coin_id) DO UPDATE SET current_price = EXCLUDED.current_price, ...
INSERT_SQL = """
INSERT INTO crypto_market (
    coin_id, symbol, name, current_price, market_cap,
    total_volume, price_change_24h, market_cap_rank,
    volatility_score, extracted_at
)
VALUES (
    %(coin_id)s, %(symbol)s, %(name)s, %(current_price)s, %(market_cap)s,
    %(total_volume)s, %(price_change_24h)s, %(market_cap_rank)s,
    %(volatility_score)s, %(extracted_at)s
);
"""


def load(records: list[dict], batch_size: int = 50) -> int:
    """
    Batch-insert records. Returns total rows inserted.
    Uses execute_batch for performance.
    """
    if not records:
        logger.warning("[Load] No records to insert.")
        return 0

    inserted = 0
    with get_cursor() as cur:
        for i in range(0, len(records), batch_size):
            batch = records[i : i + batch_size]
            psycopg2.extras.execute_batch(cur, INSERT_SQL, batch, page_size=batch_size)
            inserted += len(batch)
            logger.debug(f"[Load] Inserted batch {i // batch_size + 1} ({len(batch)} rows).")

    logger.info(f"[Load] Total {inserted} records loaded into DB.")
    return inserted


def get_latest_snapshot_count() -> int:
    """Quick sanity check: how many rows are in the table?"""
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM crypto_market;")
        return cur.fetchone()[0]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    from extract import fetch_crypto_data
    from transform import transform

    raw     = fetch_crypto_data()
    clean   = transform(raw)
    n       = load(clean)
    total   = get_latest_snapshot_count()
    print(f"✅ Loaded {n} records. Total rows in DB: {total}")
