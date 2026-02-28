"""
anomaly.py — Z-score anomaly detection on price changes and volume.
Bonus extension: detects statistically unusual market behavior.
"""

import logging
import numpy as np
import pandas as pd

from analysis import full_latest_snapshot, price_history

logger = logging.getLogger(__name__)

Z_THRESHOLD = 2.0  # flag if |z-score| > 2


def zscore_anomalies(df: pd.DataFrame, column: str, threshold: float = Z_THRESHOLD) -> pd.DataFrame:
    """
    Compute z-scores for `column` across all coins.
    Returns rows where |z| > threshold.
    """
    if df.empty or column not in df.columns:
        return pd.DataFrame()

    series   = df[column].dropna()
    mean     = series.mean()
    std      = series.std()

    if std == 0:
        return pd.DataFrame()

    df = df.copy()
    df[f"{column}_zscore"] = (df[column] - mean) / std
    anomalies = df[df[f"{column}_zscore"].abs() > threshold].copy()
    anomalies = anomalies.sort_values(f"{column}_zscore", key=abs, ascending=False)
    return anomalies


def detect_snapshot_anomalies() -> dict[str, pd.DataFrame]:
    """
    Run anomaly detection on the latest snapshot.
    Returns dict with 'price_change_anomalies' and 'volume_anomalies'.
    """
    snapshot = full_latest_snapshot()

    price_anomalies  = zscore_anomalies(snapshot, "price_change_24h")
    volume_anomalies = zscore_anomalies(snapshot, "total_volume")

    logger.info(
        f"[Anomaly] Price anomalies: {len(price_anomalies)} | "
        f"Volume anomalies: {len(volume_anomalies)}"
    )
    return {
        "price_change_anomalies": price_anomalies,
        "volume_anomalies":       volume_anomalies,
    }


def detect_time_series_anomaly(coin_id: str, window: int = 10) -> pd.DataFrame:
    """
    Detect anomalies in a coin's price history using rolling z-scores.
    Useful for spotting sudden price spikes or crashes.
    """
    hist = price_history(coin_id, limit=200)
    if hist.empty or len(hist) < window + 1:
        logger.warning(f"Not enough history for {coin_id}.")
        return pd.DataFrame()

    hist   = hist.copy()
    roll   = hist["current_price"].rolling(window)
    hist["rolling_mean"] = roll.mean()
    hist["rolling_std"]  = roll.std()
    hist["zscore"]       = (
        (hist["current_price"] - hist["rolling_mean"]) / hist["rolling_std"]
    )
    anomalies = hist[hist["zscore"].abs() > Z_THRESHOLD].copy()
    return anomalies


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    results = detect_snapshot_anomalies()

    print("\n=== Price Change Anomalies ===")
    pa = results["price_change_anomalies"]
    if pa.empty:
        print("  No anomalies detected.")
    else:
        print(pa[["name", "price_change_24h", "price_change_24h_zscore"]].to_string(index=False))

    print("\n=== Volume Anomalies ===")
    va = results["volume_anomalies"]
    if va.empty:
        print("  No anomalies detected.")
    else:
        print(va[["name", "total_volume", "total_volume_zscore"]].to_string(index=False))
