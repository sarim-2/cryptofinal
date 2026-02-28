"""
etl_pipeline.py — Orchestrates Extract → Transform → Load with scheduling.
Run directly: python etl_pipeline.py
"""

import logging
import sys
import time
from datetime import datetime, timezone

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED

from database import init_db
from extract import fetch_crypto_data
from transform import transform
from load import load

# ── Logging setup ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("etl.log", mode="a"),
    ],
)
logger = logging.getLogger("etl_pipeline")

ETL_INTERVAL_SECONDS = 300  # 5 minutes


def run_etl() -> dict:
    """Single ETL cycle. Returns a metrics dict."""
    start  = time.perf_counter()
    run_ts = datetime.now(timezone.utc)
    metrics = {"run_ts": run_ts, "status": "failed", "extracted": 0, "loaded": 0}

    try:
        logger.info("━" * 60)
        logger.info(f"[ETL] ▶ Starting pipeline at {run_ts.isoformat()}")

        # Extract
        raw = fetch_crypto_data(per_page=20)
        metrics["extracted"] = len(raw)

        # Transform
        clean = transform(raw)
        metrics["transformed"] = len(clean)

        # Load
        n = load(clean)
        metrics["loaded"] = n

        elapsed = round(time.perf_counter() - start, 2)
        metrics["elapsed_s"] = elapsed
        metrics["status"]    = "success"

        logger.info(
            f"[ETL] ✅ Complete — extracted={len(raw)}, "
            f"transformed={len(clean)}, loaded={n}, elapsed={elapsed}s"
        )

    except Exception as exc:
        logger.exception(f"[ETL] ❌ Pipeline failed: {exc}")

    return metrics


def _scheduler_listener(event):
    if event.exception:
        logger.error(f"[Scheduler] Job {event.job_id} CRASHED: {event.exception}")
    else:
        logger.info(f"[Scheduler] Job {event.job_id} completed successfully.")


def start_scheduler():
    """Run ETL immediately, then every 5 minutes."""
    logger.info("[ETL] Initializing database schema...")
    init_db()

    # Fire immediately on startup
    run_etl()

    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(
        run_etl,
        trigger="interval",
        seconds=ETL_INTERVAL_SECONDS,
        id="crypto_etl",
        name="Crypto Market ETL",
        misfire_grace_time=60,
        max_instances=1,
    )
    scheduler.add_listener(_scheduler_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)

    logger.info(
        f"[ETL] Scheduler started. Running every {ETL_INTERVAL_SECONDS}s. Press Ctrl+C to stop."
    )
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("[ETL] Scheduler stopped by user.")
        scheduler.shutdown(wait=False)


if __name__ == "__main__":
    start_scheduler()
