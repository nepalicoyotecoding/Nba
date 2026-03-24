"""Unit tests for ROI summary calculations."""

import datetime
import pytest
from unittest.mock import MagicMock

from src.audit.roi import get_roi_summary


def _make_audit_result(pnl: float | None, tier: str = "A", game_date=None):
    r = MagicMock()
    r.pnl = pnl
    r.tier = tier
    r.game_date = game_date or datetime.date(2025, 1, 1)
    return r


def _factory_with_results(results):
    mock_session = MagicMock()
    mock_q = MagicMock()
    mock_q.filter.return_value = mock_q
    mock_q.all.return_value = results
    mock_session.query.return_value = mock_q
    mock_session.__enter__ = lambda s: mock_session
    mock_session.__exit__ = MagicMock(return_value=False)
    return MagicMock(return_value=mock_session)


class TestGetROISummary:
    def test_empty_returns_zero_total(self):
        factory = _factory_with_results([])
        result = get_roi_summary(session_factory=factory)
        assert result["total"] == 0
        assert result["win_rate"] is None
        assert result["total_pnl"] == 0.0

    def test_all_wins(self):
        results = [_make_audit_result(1.0) for _ in range(5)]
        factory = _factory_with_results(results)
        summary = get_roi_summary(session_factory=factory)
        assert summary["wins"] == 5
        assert summary["losses"] == 0
        assert summary["win_rate"] == pytest.approx(1.0)
        assert summary["total_pnl"] == pytest.approx(5.0)

    def test_mixed_win_loss(self):
        results = [
            _make_audit_result(1.0),
            _make_audit_result(1.0),
            _make_audit_result(-1.0),
        ]
        factory = _factory_with_results(results)
        summary = get_roi_summary(session_factory=factory)
        assert summary["wins"] == 2
        assert summary["losses"] == 1
        assert summary["win_rate"] == pytest.approx(2 / 3)
        assert summary["total_pnl"] == pytest.approx(1.0)
