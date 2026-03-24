"""
ROI summary queries over the audit_results table.
"""

import datetime
import logging
from typing import Optional

from sqlalchemy import func

from src.models import AuditResult, get_session_factory

logger = logging.getLogger(__name__)


def get_roi_summary(
    start_date: Optional[datetime.date] = None,
    end_date: Optional[datetime.date] = None,
    tier: Optional[str] = None,
    session_factory=None,
) -> dict:
    """
    Return a summary dict with win rate and cumulative unit P&L.

    Parameters
    ----------
    start_date / end_date : inclusive date range (defaults to all-time)
    tier                  : filter to 'A', 'B', or 'C'; None = all tiers
    """
    if session_factory is None:
        session_factory = get_session_factory()

    with session_factory() as session:
        q = session.query(AuditResult).filter(AuditResult.pnl.isnot(None))

        if start_date:
            q = q.filter(AuditResult.game_date >= start_date)
        if end_date:
            q = q.filter(AuditResult.game_date <= end_date)
        if tier:
            q = q.filter(AuditResult.tier == tier)

        results = q.all()

    if not results:
        return {"total": 0, "wins": 0, "losses": 0, "win_rate": None, "total_pnl": 0.0}

    total = len(results)
    wins = sum(1 for r in results if r.pnl and r.pnl > 0)
    losses = total - wins
    total_pnl = sum(r.pnl for r in results if r.pnl is not None)

    return {
        "total": total,
        "wins": wins,
        "losses": losses,
        "win_rate": wins / total if total else None,
        "total_pnl": round(total_pnl, 2),
    }


def get_roi_by_tier(
    start_date: Optional[datetime.date] = None,
    end_date: Optional[datetime.date] = None,
    session_factory=None,
) -> dict[str, dict]:
    """Return ROI summary broken down by tier."""
    return {
        tier: get_roi_summary(start_date, end_date, tier=tier, session_factory=session_factory)
        for tier in ("A", "B", "C")
    }
