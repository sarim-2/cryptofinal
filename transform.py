"""
transform.py — Clean, normalize, and feature-engineer raw CoinGecko records.
"""

import logging
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)

NUMERIC_FIELDS = [
    "current_price",
    "market_cap",
    "total_volume",
    "price_change_percentage_24h",
    "market_cap_rank",
]


def transform(raw_records: list[dict]) -> list[dict]:
    """
    Pipeline:
      1. Drop records with null critical fields.
      2. Coerce numeric types.
      3. Engineer volatility_score.
      4. Normalize field names for DB schema.
      5. Stamp extracted_at (UTC).
    Returns cleaned list ready for load.
    """
    transformed = []
    skipped     = 0

    for rec in raw_records:
        result = _process_record(rec)
        if result is None:
            skipped += 1
            continue
        transformed.append(result)

    logger.info(
        f"[Transform] {len(transformed)} records ready, {skipped} dropped."
    )
    return transformed


def _process_record(rec: dict) -> Optional[dict]:
    """Transform a single raw record. Returns None if it should be dropped."""

    # --- 1. Null guard on critical fields ---
    critical = ["id", "symbol", "name", "current_price", "market_cap", "total_volume"]
    for field in critical:
        if rec.get(field) is None:
            logger.debug(f"Dropping {rec.get('id', '?')}: null {field}")
            return None

    # --- 2. Coerce numeric fields ---
    coerced = {}
    for field in NUMERIC_FIELDS:
        raw_val = rec.get(field)
        coerced[field] = _safe_numeric(raw_val, field)

    # --- 3. Feature engineering ---
    price_change = coerced.get("price_change_percentage_24h") or 0.0
    volume       = coerced.get("total_volume") or 0.0
    volatility_score = round(abs(price_change) * volume, 2)

    # --- 4. Normalize to DB column names ---
    return {
        "coin_id":          str(rec["id"]).strip().lower(),
        "symbol":           str(rec["symbol"]).strip().upper(),
        "name":             str(rec["name"]).strip(),
        "current_price":    coerced["current_price"],
        "market_cap":       int(coerced["market_cap"] or 0),
        "total_volume":     int(coerced["total_volume"] or 0),
        "price_change_24h": coerced["price_change_percentage_24h"],
        "market_cap_rank":  int(coerced["market_cap_rank"] or 0),
        "volatility_score": volatility_score,
        "extracted_at":     datetime.now(timezone.utc),
    }


def _safe_numeric(value, field_name: str) -> Optional[float]:
    """Coerce to float; log and return None on failure."""
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        logger.warning(f"Could not coerce field '{field_name}' value '{value}' to float.")
        return None


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    from extract import fetch_crypto_data
    raw   = fetch_crypto_data()
    clean = transform(raw)
    print(f"✅ Transformed {len(clean)} records.")
    if clean:
        print("Sample:", {k: v for k, v in list(clean[0].items())[:5]})
