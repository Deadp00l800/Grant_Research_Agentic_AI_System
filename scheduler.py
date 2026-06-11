"""
Scheduling daemon (Phase 7.2, Option B).

Runs main.run_pipeline every day at 6:00 AM US/Eastern using APScheduler.
For Option A (system cron) and Option C (GitHub Actions), see README.md and
.github/workflows/daily_grant_search.yml.

Usage:
    python scheduler.py
"""

from __future__ import annotations

import asyncio
import logging

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from main import run_pipeline
from src.config.settings import settings
from src.utils.logging_config import setup_logging

logger = logging.getLogger("grant_research.scheduler")


def job() -> None:
    logger.info("Scheduled run triggered.")
    try:
        asyncio.run(run_pipeline(settings.dry_run))
    except Exception:
        logger.exception("Scheduled run failed.")


def main() -> None:
    setup_logging(settings.log_dir, settings.log_level)

    scheduler = BlockingScheduler(timezone="America/New_York")
    scheduler.add_job(
        job,
        trigger=CronTrigger(hour=6, minute=0),
        id="daily_grant_research",
        name="Daily Grant Research (6:00 AM ET)",
        misfire_grace_time=3600,
    )

    logger.info("Scheduler started. Daily run scheduled for 06:00 America/New_York.")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped.")


if __name__ == "__main__":
    main()
