"""Unit tests for the audit P&L calculation."""

import pytest
from src.audit.scorer import _unit_pnl


class TestUnitPnL:
    # ── Over picks (projection > market_line) ───────────────────────────────

    def test_over_pick_win(self):
        # projected 23 > line 20, actual 22 > 20 → WIN
        assert _unit_pnl(actual=22.0, market_line=20.0, projection=23.0) == pytest.approx(1.0)

    def test_over_pick_loss(self):
        # projected 23 > line 20, actual 19 < 20 → LOSS
        assert _unit_pnl(actual=19.0, market_line=20.0, projection=23.0) == pytest.approx(-1.0)

    def test_over_pick_exactly_on_line_is_loss(self):
        # actual == line: NOT strictly greater → LOSS
        assert _unit_pnl(actual=20.0, market_line=20.0, projection=23.0) == pytest.approx(-1.0)

    # ── Under picks (projection <= market_line) ──────────────────────────────

    def test_under_pick_win(self):
        # projected 17 < line 20, actual 19 < 20 → WIN
        assert _unit_pnl(actual=19.0, market_line=20.0, projection=17.0) == pytest.approx(1.0)

    def test_under_pick_loss(self):
        # projected 17 < line 20, actual 21 > 20 → LOSS
        assert _unit_pnl(actual=21.0, market_line=20.0, projection=17.0) == pytest.approx(-1.0)

    # ── Edge cases ───────────────────────────────────────────────────────────

    def test_no_actual_returns_none(self):
        assert _unit_pnl(actual=None, market_line=20.0, projection=23.0) is None

    def test_no_projection_treated_as_under_pick(self):
        # projection=None → treated as under; actual 19 < 20 → WIN
        assert _unit_pnl(actual=19.0, market_line=20.0, projection=None) == pytest.approx(1.0)
