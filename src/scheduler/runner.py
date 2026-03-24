"""
APScheduler runner.

Schedule (all times Eastern):
  09:00  — Morning ingest (schedule, box scores, injuries)
  Hourly — Props refresh + analytics
  09:00 / 13:00 / 17:00 — Extra injury report refreshes (3× daily)
  03:00  — Nightly audit (Win/Loss/ROI)
"""

import logging
import signal
import sys

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from src.config import config
from src.scheduler.jobs import (
    job_injury_refresh,
    job_morning_ingest,
    job_nightly_audit,
    job_hourly_props,
)

logger = logging.getLogger(__name__)


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def start_scheduler() -> None:
    _setup_logging()
    tz = config.SCHEDULER_TIMEZONE

    scheduler = BlockingScheduler(timezone=tz)

    # 09:00 ET — morning ingest
    scheduler.add_job(
        job_morning_ingest,
        CronTrigger(hour=9, minute=0, timezone=tz),
        id="morning_ingest",
        name="Morning Ingest",
        max_instances=1,
        misfire_grace_time=300,
    )

    # Hourly — props + analysis
    scheduler.add_job(
        job_hourly_props,
        CronTrigger(minute=0, timezone=tz),
        id="hourly_props",
        name="Hourly Props Refresh",
        max_instances=1,
        misfire_grace_time=120,
    )

    # Injury refreshes at 09:00, 13:00, 17:00 ET (3× daily per spec)
    for hour in (9, 13, 17):
        scheduler.add_job(
            job_injury_refresh,
            CronTrigger(hour=hour, minute=5, timezone=tz),
            id=f"injury_refresh_{hour}",
            name=f"Injury Refresh {hour:02d}:05",
            max_instances=1,
            misfire_grace_time=300,
        )

    # 03:00 ET — nightly audit
    scheduler.add_job(
        job_nightly_audit,
        CronTrigger(hour=3, minute=0, timezone=tz),
        id="nightly_audit",
        name="Nightly Audit",
        max_instances=1,
        misfire_grace_time=600,
    )

    def _graceful_shutdown(signum, frame):
        logger.info("Shutdown signal received — stopping scheduler")
        scheduler.shutdown(wait=False)
        sys.exit(0)

    signal.signal(signal.SIGTERM, _graceful_shutdown)
    signal.signal(signal.SIGINT, _graceful_shutdown)

    logger.info("NBA Analytics Scheduler started (tz=%s)", tz)
    logger.info("Jobs registered: %s", [j.name for j in scheduler.get_jobs()])

    scheduler.start()


if __name__ == "__main__":
    start_scheduler()
