"""
database.py — PostgreSQL connection, schema creation, and index management.
"""

import os
import logging
import psycopg2
from psycopg2 import pool
from contextlib import contextmanager
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     int(os.getenv("DB_PORT", 5432)),
    "dbname":   os.getenv("DB_NAME", "crypto_db"),
    "user":     os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
}

# Connection pool: min 2, max 10 connections
_pool: pool.ThreadedConnectionPool | None = None


def get_pool() -> pool.ThreadedConnectionPool:
    global _pool
    if _pool is None or _pool.closed:
        _pool = pool.ThreadedConnectionPool(minconn=2, maxconn=10, **DB_CONFIG)
        logger.info("Connection pool created.")
    return _pool


@contextmanager
def get_connection():
    """Yield a connection from the pool, auto-commit or rollback."""
    conn = get_pool().getconn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        get_pool().putconn(conn)


@contextmanager
def get_cursor():
    """Yield a cursor; handles commit/rollback automatically."""
    with get_connection() as conn:
        cur = conn.cursor()
        try:
            yield cur
        finally:
            cur.close()


CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS crypto_market (
    id               SERIAL PRIMARY KEY,
    coin_id          TEXT        NOT NULL,
    symbol           TEXT        NOT NULL,
    name             TEXT        NOT NULL,
    current_price    FLOAT,
    market_cap       BIGINT,
    total_volume     BIGINT,
    price_change_24h FLOAT,
    market_cap_rank  INTEGER,
    volatility_score FLOAT,
    extracted_at     TIMESTAMP   NOT NULL DEFAULT NOW()
);
"""

CREATE_INDEXES_SQL = [
    "CREATE INDEX IF NOT EXISTS idx_coin_id       ON crypto_market (coin_id);",
    "CREATE INDEX IF NOT EXISTS idx_extracted_at  ON crypto_market (extracted_at);",
    "CREATE INDEX IF NOT EXISTS idx_market_cap    ON crypto_market (market_cap DESC);",
]


def init_db():
    """Create table and indexes. Safe to call multiple times."""
    with get_cursor() as cur:
        cur.execute(CREATE_TABLE_SQL)
        for idx_sql in CREATE_INDEXES_SQL:
            cur.execute(idx_sql)
    logger.info("Database schema initialized.")


def close_pool():
    global _pool
    if _pool and not _pool.closed:
        _pool.closeall()
        logger.info("Connection pool closed.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    init_db()
    print("✅ Database initialized successfully.")
