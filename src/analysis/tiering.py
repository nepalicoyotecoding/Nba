"""
Tiering system.

Tier A  — High Edge (>15%),   Low Volatility (CV < 0.20)
Tier B  — Solid Edge (>10%),  Moderate Volatility
Tier C  — High Variance / Speculative (everything else with positive edge)
None    — No meaningful edge or missing data
"""

from typing import Optional

from src.config import config


def assign_tier(
    edge: Optional[float],
    cv: Optional[float],
) -> Optional[str]:
    """
    Return 'A', 'B', 'C', or None.

    Parameters
    ----------
    edge:
        Relative edge fraction, e.g. 0.18 for 18 %.
    cv:
        Coefficient of Variation from the rolling window.
    """
    if edge is None:
        return None

    abs_edge = abs(edge)

    if abs_edge >= config.TIER_A_EDGE_MIN and (cv is not None and cv < config.TIER_A_CV_MAX):
        return "A"

    if abs_edge >= config.TIER_B_EDGE_MIN:
        return "B"

    if abs_edge > 0:
        return "C"

    return None
