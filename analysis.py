"""
analysis.py — SQL-driven analytics queries over crypto_market table.
"""

import logging
from dataclasses import dataclass
from typing import Optional

import pandas as pd

from database import get_cursor

logger = logging.getLogger(__name__)


# ── Helper ─────────────────────────────────────────────────────────────────────

def _query_df(sql: str, params=None) -> pd.DataFrame:
    with get_cursor() as cur:
        cur.execute(sql, params)
        rows    = cur.fetchall()
        columns = [desc[0] for desc in cur.description]
    return pd.DataFrame(rows, columns=columns)


# ── Core Analytics ─────────────────────────────────────────────────────────────

def top_gainers(n: int = 5) -> pd.DataFrame:
    """Top N coins by 24h price change (latest snapshot only)."""
    sql = """
    WITH latest AS (
        SELECT DISTINCT ON (coin_id)
               coin_id, symbol, name, current_price,
               price_change_24h, market_cap_rank
        FROM   crypto_market
        ORDER  BY coin_id, extracted_at DESC
    )
    SELECT name, symbol, current_price, price_change_24h
    FROM   latest
    ORDER  BY price_change_24h DESC
    LIMIT  %(n)s;
    """
    return _query_df(sql, {"n": n})


def top_by_market_cap(n: int = 5) -> pd.DataFrame:
    """Top N coins by market cap (latest snapshot)."""
    sql = """
    WITH latest AS (
        SELECT DISTINCT ON (coin_id)
               coin_id, symbol, name, current_price,
               market_cap, market_cap_rank
        FROM   crypto_market
        ORDER  BY coin_id, extracted_at DESC
    )
    SELECT name, symbol, market_cap, market_cap_rank, current_price
    FROM   latest
    ORDER  BY market_cap DESC
    LIMIT  %(n)s;
    """
    return _query_df(sql, {"n": n})


def average_market_cap() -> float:
    """Average market cap across all coins in latest snapshot."""
    sql = """
    SELECT AVG(market_cap) AS avg_market_cap
    FROM (
        SELECT DISTINCT ON (coin_id) market_cap
        FROM   crypto_market
        ORDER  BY coin_id, extracted_at DESC
    ) sub;
    """
    with get_cursor() as cur:
        cur.execute(sql)
        val = cur.fetchone()[0]
    return float(val) if val else 0.0


def total_market_value() -> float:
    """Sum of market caps from latest snapshot."""
    sql = """
    SELECT SUM(market_cap) AS total_market_cap
    FROM (
        SELECT DISTINCT ON (coin_id) market_cap
        FROM   crypto_market
        ORDER  BY coin_id, extracted_at DESC
    ) sub;
    """
    with get_cursor() as cur:
        cur.execute(sql)
        val = cur.fetchone()[0]
    return float(val) if val else 0.0


def volatility_ranking(n: int = 20) -> pd.DataFrame:
    """Rank coins by volatility_score (latest snapshot)."""
    sql = """
    WITH latest AS (
        SELECT DISTINCT ON (coin_id)
               coin_id, symbol, name, volatility_score,
               price_change_24h, total_volume
        FROM   crypto_market
        ORDER  BY coin_id, extracted_at DESC
    )
    SELECT
        name, symbol, volatility_score,
        price_change_24h, total_volume,
        RANK() OVER (ORDER BY volatility_score DESC) AS volatility_rank
    FROM   latest
    ORDER  BY volatility_score DESC
    LIMIT  %(n)s;
    """
    return _query_df(sql, {"n": n})


def price_history(coin_id: str, limit: int = 50) -> pd.DataFrame:
    """Time-series of price snapshots for a specific coin."""
    sql = """
    SELECT extracted_at, current_price, total_volume, price_change_24h
    FROM   crypto_market
    WHERE  coin_id = %(coin_id)s
    ORDER  BY extracted_at DESC
    LIMIT  %(limit)s;
    """
    df = _query_df(sql, {"coin_id": coin_id.lower(), "limit": limit})
    return df.sort_values("extracted_at")


def full_latest_snapshot() -> pd.DataFrame:
    """All coins from the most recent ETL run."""
    sql = """
    WITH latest AS (
        SELECT DISTINCT ON (coin_id)
               coin_id, symbol, name, current_price,
               market_cap, total_volume, price_change_24h,
               market_cap_rank, volatility_score, extracted_at
        FROM   crypto_market
        ORDER  BY coin_id, extracted_at DESC
    )
    SELECT * FROM latest
    ORDER  BY market_cap_rank;
    """
    return _query_df(sql)


def market_summary() -> dict:
    """Aggregate KPIs for the dashboard header."""
    total_cap  = total_market_value()
    avg_cap    = average_market_cap()
    gainers    = top_gainers(1)
    volatile   = volatility_ranking(1)

    highest_gainer  = gainers.iloc[0]["name"]      if not gainers.empty  else "N/A"
    gainer_pct      = gainers.iloc[0]["price_change_24h"] if not gainers.empty else 0.0
    most_volatile   = volatile.iloc[0]["name"]     if not volatile.empty else "N/A"

    return {
        "total_market_cap":   total_cap,
        "average_market_cap": avg_cap,
        "highest_gainer":     highest_gainer,
        "gainer_pct":         gainer_pct,
        "most_volatile_coin": most_volatile,
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("\n=== Market Summary ===")
    summary = market_summary()
    for k, v in summary.items():
        print(f"  {k}: {v:,.2f}" if isinstance(v, float) else f"  {k}: {v}")

    print("\n=== Top 5 Gainers ===")
    print(top_gainers().to_string(index=False))

    print("\n=== Top 5 by Market Cap ===")
    print(top_by_market_cap().to_string(index=False))

    print("\n=== Volatility Ranking ===")
    print(volatility_ranking().to_string(index=False))
