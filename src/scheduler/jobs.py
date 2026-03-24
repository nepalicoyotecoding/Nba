"""
Scheduled job functions — each called by APScheduler.

Jobs are intentionally thin wrappers that delegate to domain modules,
making them easy to test in isolation.
"""

import logging

logger = logging.getLogger(__name__)


def job_morning_ingest() -> None:
    """09:00 ET — Load today's schedule, opening lines, box scores, injuries."""
    logger.info("=== Morning Ingest (09:00) ===")
    from src.ingest.schedule import ingest_schedule
    from src.ingest.box_scores import ingest_box_scores
    from src.ingest.injuries import ingest_injuries

    ingest_schedule()
    ingest_box_scores()   # refresh recent game logs for projection baseline
    ingest_injuries()


def job_hourly_props() -> None:
    """Hourly — Refresh player prop odds and re-run analytics."""
    logger.info("=== Hourly Props Refresh ===")
    from src.ingest.odds import ingest_props
    from src.ingest.injuries import ingest_injuries
    from src.analysis.engine import run_analysis

    ingest_injuries()   # injury status can change throughout the day
    ingest_props()
    run_analysis()


def job_injury_refresh() -> None:
    """Injury report refresh (runs at 09:00, 13:00, 17:00 ET via separate triggers)."""
    logger.info("=== Injury Report Refresh ===")
    from src.ingest.injuries import ingest_injuries

    ingest_injuries()


def job_nightly_audit() -> None:
    """03:00 ET — Scrape final scores, record Win/Loss/ROI."""
    logger.info("=== Nightly Audit (03:00) ===")
    from src.audit.scorer import run_audit

    run_audit()
