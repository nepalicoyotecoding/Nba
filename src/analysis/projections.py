"""
Model projections: rolling mean of the last N games for a player/stat.

This is the simplest defensible projection baseline.  Swap in a fancier
model (regression, ML) by replacing `compute_projection` without changing
the rest of the pipeline.
"""

import logging
from typing import Optional

import numpy as np

from src.config import config
from src.models import PlayerStat, get_session_factory

logger = logging.getLogger(__name__)


def get_recent_values(
    player_name: str,
    stat_type: str,
    window: int | None = None,
    session_factory=None,
) -> list[float]:
    """
    Return the *window* most-recent stat values for *player_name*/*stat_type*,
    ordered oldest-first.
    """
    if window is None:
        window = config.ROLLING_WINDOW
    if session_factory is None:
        session_factory = get_session_factory()

    with session_factory() as session:
        rows = (
            session.query(PlayerStat.value)
            .filter_by(player_name=player_name, stat_type=stat_type)
            .order_by(PlayerStat.game_date.desc())
            .limit(window)
            .all()
        )

    values = [r[0] for r in rows]
    return list(reversed(values))  # oldest first


def compute_projection(
    player_name: str,
    stat_type: str,
    window: int | None = None,
    session_factory=None,
) -> Optional[float]:
    """Rolling mean projection.  Returns None when insufficient history."""
    values = get_recent_values(player_name, stat_type, window, session_factory)
    if not values:
        return None
    return float(np.mean(values))


def compute_cv(
    player_name: str,
    stat_type: str,
    window: int | None = None,
    session_factory=None,
) -> Optional[float]:
    """
    Coefficient of Variation = std / mean for last *window* games.
    Returns None when mean == 0 or insufficient data.
    """
    values = get_recent_values(player_name, stat_type, window, session_factory)
    if len(values) < 2:
        return None
    mean = np.mean(values)
    if mean == 0:
        return None
    return float(np.std(values, ddof=1) / mean)
