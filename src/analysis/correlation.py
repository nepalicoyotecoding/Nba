"""
Correlation guardrails.

1. Blowout risk  — flag when the game spread exceeds the threshold.
2. Same-team dependency — flag when multiple props from the same team/game
   are already tiered A or B (stacking risk).
"""

from __future__ import annotations

import logging
from typing import Iterable

from src.config import config

logger = logging.getLogger(__name__)


def is_blowout_risk(market_spread: float | None) -> bool:
    """
    Return True when the absolute spread implies a likely blowout,
    degrading late-game player usage and prop reliability.
    """
    if market_spread is None:
        return False
    return abs(market_spread) > config.BLOWOUT_SPREAD_THRESHOLD


def flag_same_team_correlations(
    props: Iterable[dict],
) -> list[dict]:
    """
    Given a list of prop dicts (each with keys: game_id, team, tier, player_name),
    set same_team_corr_flag=True on props where two or more high-tier (A/B) picks
    share the same game_id + team combination.

    Returns the modified list.
    """
    props = list(props)

    # Count Tier A/B props per (game_id, team)
    from collections import defaultdict

    team_counts: dict[tuple, int] = defaultdict(int)
    for p in props:
        if p.get("tier") in ("A", "B"):
            key = (p.get("game_id"), p.get("team"))
            team_counts[key] += 1

    # Flag props in teams with more than one A/B pick
    for p in props:
        key = (p.get("game_id"), p.get("team"))
        if team_counts.get(key, 0) > 1 and p.get("tier") in ("A", "B"):
            p["same_team_corr_flag"] = True
            logger.debug(
                "Same-team correlation flag: %s (%s, game %s)",
                p.get("player_name"),
                p.get("team"),
                p.get("game_id"),
            )
        else:
            p.setdefault("same_team_corr_flag", False)

    return props
