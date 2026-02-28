"""
api.py — FastAPI REST interface over the analytics layer.
Bonus extension.
Run: uvicorn api:app --reload --port 8000
Docs: http://localhost:8000/docs
"""

from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import analysis as anl
import anomaly as anom

app = FastAPI(
    title="CryptoMatrix API",
    description="Real-time crypto analytics REST API powered by CoinGecko ETL",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


# ── Response models ────────────────────────────────────────────────────────────

class SummaryResponse(BaseModel):
    total_market_cap:   float
    average_market_cap: float
    highest_gainer:     str
    gainer_pct:         float
    most_volatile_coin: str
    retrieved_at:       datetime


# ── Endpoints ──────────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "service": "CryptoMatrix API", "version": "1.0.0"}


@app.get("/summary", response_model=SummaryResponse, tags=["Analytics"])
def get_summary():
    """Aggregate KPIs: total market cap, top gainer, most volatile."""
    try:
        data = anl.market_summary()
        data["retrieved_at"] = datetime.utcnow()
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/coins", tags=["Analytics"])
def get_coins():
    """Full latest snapshot of all tracked coins."""
    df = anl.full_latest_snapshot()
    return df.to_dict(orient="records")


@app.get("/top-gainers", tags=["Analytics"])
def get_top_gainers(n: int = Query(default=5, ge=1, le=20)):
    """Top N coins by 24h price change."""
    df = anl.top_gainers(n)
    return df.to_dict(orient="records")


@app.get("/top-market-cap", tags=["Analytics"])
def get_top_market_cap(n: int = Query(default=5, ge=1, le=20)):
    """Top N coins by market capitalization."""
    df = anl.top_by_market_cap(n)
    return df.to_dict(orient="records")


@app.get("/volatility", tags=["Analytics"])
def get_volatility(n: int = Query(default=10, ge=1, le=20)):
    """Volatility ranking for top N coins."""
    df = anl.volatility_ranking(n)
    return df.to_dict(orient="records")


@app.get("/coins/{coin_id}/history", tags=["Analytics"])
def get_coin_history(coin_id: str, limit: int = Query(default=50, ge=1, le=200)):
    """Price history snapshots for a specific coin."""
    df = anl.price_history(coin_id, limit)
    if df.empty:
        raise HTTPException(status_code=404, detail=f"No data for coin: {coin_id}")
    return df.to_dict(orient="records")


@app.get("/anomalies", tags=["Analytics"])
def get_anomalies():
    """Z-score anomaly detection on latest snapshot."""
    results = anom.detect_snapshot_anomalies()
    return {
        "price_change_anomalies": results["price_change_anomalies"].to_dict(orient="records"),
        "volume_anomalies":       results["volume_anomalies"].to_dict(orient="records"),
    }
