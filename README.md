# CryptoMatrix — Real-Time Crypto Analytics Platform

> **Full-stack ETL + Analytics + Live Dashboard** built with Python, PostgreSQL, and Streamlit.

---

## Architecture

```
[ CoinGecko API ]
      ↓
  extract.py        ← HTTP requests, validation, raw JSON logging
      ↓
  transform.py      ← Cleaning, type coercion, volatility_score feature
      ↓
  load.py           ← Batch UPSERT into PostgreSQL
      ↓
  database.py       ← Connection pool, schema, indexes
      ↓
  analysis.py       ← SQL aggregations & analytics
      ↓
  dashboard.py      ← Streamlit live dashboard (auto-refresh 60s)

  etl_pipeline.py   ← Orchestrator (APScheduler, every 5 min)
  anomaly.py        ← Z-score anomaly detection  [BONUS]
  api.py            ← FastAPI REST endpoints       [BONUS]
```

---

## Quick Start (Local)

### 1. Prerequisites
- Python 3.11+
- PostgreSQL 14+

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure environment
```bash
cp .env.example .env
# Edit .env with your DB credentials
```

### 4. Initialize database
```bash
python database.py
```

### 5. Run ETL pipeline (stays running, fires every 5 min)
```bash
python etl_pipeline.py
```

### 6. Launch dashboard (in another terminal)
```bash
streamlit run dashboard.py
# → http://localhost:8501
```

### 7. (Optional) Launch REST API
```bash
uvicorn api:app --reload --port 8000
# Swagger docs → http://localhost:8000/docs
```

---

## Quick Start (Docker — recommended)

```bash
cp .env.example .env
docker-compose up --build
```

| Service       | URL                           |
|---------------|-------------------------------|
| Dashboard     | http://localhost:8501          |
| REST API      | http://localhost:8000/docs     |
| PostgreSQL    | localhost:5432                 |

---

## Module Reference

| File              | Responsibility                             |
|-------------------|--------------------------------------------|
| `database.py`     | DB connection pool, schema init, indexes   |
| `extract.py`      | CoinGecko API fetch, validation, raw logs  |
| `transform.py`    | Cleaning, coercion, `volatility_score`     |
| `load.py`         | Batch UPSERT into `crypto_market`          |
| `etl_pipeline.py` | Orchestrator + APScheduler (5 min)         |
| `analysis.py`     | SQL analytics: gainers, cap, volatility    |
| `dashboard.py`    | Streamlit live dashboard                   |
| `anomaly.py`      | Z-score anomaly detection **[BONUS]**      |
| `api.py`          | FastAPI REST API **[BONUS]**               |

---

## Database Schema

```sql
CREATE TABLE crypto_market (
    id               SERIAL PRIMARY KEY,
    coin_id          TEXT,
    symbol           TEXT,
    name             TEXT,
    current_price    FLOAT,
    market_cap       BIGINT,
    total_volume     BIGINT,
    price_change_24h FLOAT,
    market_cap_rank  INTEGER,
    volatility_score FLOAT,          -- Feature: abs(price_change_24h) * total_volume
    extracted_at     TIMESTAMP
);
-- Indexes on coin_id and extracted_at
```

---

## Dashboard Features

**KPI Cards**
- Total Market Cap
- Top Gainer (24h) with % change
- Most Volatile Coin
- Average Price

**Charts**
- Market Cap bar chart (top 10)
- 24h Price Change bar chart (green/red)
- Volume Comparison
- Volatility scatter plot

**Additional**
- Price history drill-down (per coin)
- Full live market data table (color-coded)
- Auto-refresh every 60 seconds
- Manual refresh button

---

## REST API Endpoints

| Method | Endpoint                       | Description                  |
|--------|--------------------------------|------------------------------|
| GET    | `/`                            | Health check                 |
| GET    | `/summary`                     | Market KPIs                  |
| GET    | `/coins`                       | Full snapshot                |
| GET    | `/top-gainers?n=5`             | Top gainers                  |
| GET    | `/top-market-cap?n=5`          | Top by market cap            |
| GET    | `/volatility?n=10`             | Volatility ranking           |
| GET    | `/coins/{coin_id}/history`     | Historical snapshots         |
| GET    | `/anomalies`                   | Z-score anomalies            |

---

## Evaluation Checklist

| Criteria              | Implementation                                              |
|-----------------------|-------------------------------------------------------------|
| Clean Architecture    | Separate modules per layer, no cross-contamination          |
| ETL Design            | extract → transform → load, orchestrated by APScheduler     |
| Database Schema       | Typed schema + 3 indexes + connection pool                  |
| Feature Engineering   | `volatility_score = abs(price_change_24h) * total_volume`  |
| Error Handling        | try/except, retry logic, null guards, transaction rollback  |
| SQL Aggregations      | GROUP BY, ORDER BY, DISTINCT ON, window functions           |
| Dashboard Interactivity | 4 KPI cards, 4 charts, drill-down, auto-refresh 60s       |
| Code Modularity       | 7 modules, each single-responsibility                       |
| Logging               | File + stdout, INFO/DEBUG levels, ETL run metrics           |

## Bonus Completed

- [x] Dockerize (Dockerfile + docker-compose.yml)
- [x] FastAPI REST API (api.py)
- [x] Z-score anomaly detection (anomaly.py)
- [ ] Redis caching (add with `st.cache_data` or Redis client)
- [ ] Cloud deployment (Heroku / Railway / Render ready)
