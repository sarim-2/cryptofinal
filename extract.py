"""
extract.py — Pull top-N coins from CoinGecko API, validate, and log raw JSON.
"""

import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

COINGECKO_URL = "https://api.coingecko.com/api/v3/coins/markets"
RAW_LOG_DIR   = Path("raw_logs")
RAW_LOG_DIR.mkdir(exist_ok=True)

REQUIRED_FIELDS = {
    "id", "symbol", "name", "current_price",
    "market_cap", "total_volume", "price_change_percentage_24h",
    "market_cap_rank",
}


def fetch_crypto_data(
    vs_currency: str = "usd",
    per_page: int = 20,
    page: int = 1,
    max_retries: int = 3,
    retry_delay: float = 5.0,
) -> list[dict]:
    """
    Fetch market data from CoinGecko.
    Retries on transient failures. Returns validated list of coin dicts.
    """
    params = {
        "vs_currency": vs_currency,
        "order":       "market_cap_desc",
        "per_page":    per_page,
        "page":        page,
        "sparkline":   "false",
    }

    for attempt in range(1, max_retries + 1):
        try:
            logger.info(f"[Extract] Attempt {attempt} — fetching {per_page} coins...")
            resp = requests.get(COINGECKO_URL, params=params, timeout=15)

            if resp.status_code == 429:
                wait = float(resp.headers.get("Retry-After", retry_delay * attempt))
                logger.warning(f"Rate limited. Waiting {wait}s...")
                time.sleep(wait)
                continue

            resp.raise_for_status()
            data: list[dict] = resp.json()

            if not isinstance(data, list) or len(data) == 0:
                raise ValueError("Unexpected API response format.")

            # Save raw JSON for audit / debugging
            _save_raw(data)

            validated = _validate_records(data)
            logger.info(f"[Extract] Fetched {len(validated)} valid records.")
            return validated

        except requests.RequestException as exc:
            logger.error(f"[Extract] Request error on attempt {attempt}: {exc}")
            if attempt < max_retries:
                time.sleep(retry_delay)
            else:
                raise

    return []


def _validate_records(records: list[dict]) -> list[dict]:
    """Drop records missing required fields."""
    valid = []
    for rec in records:
        missing = REQUIRED_FIELDS - rec.keys()
        if missing:
            logger.warning(f"Dropping {rec.get('id', '?')} — missing fields: {missing}")
            continue
        valid.append(rec)
    return valid


def _save_raw(data: list[dict]):
    """Persist raw API response to disk for lineage / debugging."""
    ts     = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    fpath  = RAW_LOG_DIR / f"raw_{ts}.json"
    with open(fpath, "w") as f:
        json.dump(data, f, indent=2)
    logger.debug(f"[Extract] Raw data saved → {fpath}")

    # Keep only the last 50 raw files to avoid disk bloat
    files = sorted(RAW_LOG_DIR.glob("raw_*.json"))
    for old in files[:-50]:
        old.unlink()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    coins = fetch_crypto_data()
    print(f"✅ Extracted {len(coins)} coins. First: {coins[0]['name'] if coins else 'N/A'}")
