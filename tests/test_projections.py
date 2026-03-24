"""Unit tests for rolling projections and CV computation."""

import datetime
import pytest

from unittest.mock import MagicMock, patch

from src.analysis.projections import compute_cv, compute_projection, get_recent_values


def _mock_session_factory(values: list[float]):
    """Return a session factory mock that yields *values* as stat query results."""
    rows = [(v,) for v in values]

    mock_query = MagicMock()
    mock_query.filter_by.return_value = mock_query
    mock_query.order_by.return_value = mock_query
    mock_query.limit.return_value = mock_query
    mock_query.all.return_value = rows

    mock_session = MagicMock()
    mock_session.query.return_value = mock_query
    mock_session.__enter__ = lambda s: mock_session
    mock_session.__exit__ = MagicMock(return_value=False)

    factory = MagicMock(return_value=mock_session)
    return factory


class TestGetRecentValues:
    def test_returns_values_reversed(self):
        factory = _mock_session_factory([25.0, 20.0, 30.0])
        # DB returns newest-first; get_recent_values reverses to oldest-first
        result = get_recent_values("LeBron", "points", window=3, session_factory=factory)
        assert result == [30.0, 20.0, 25.0]

    def test_empty_returns_empty_list(self):
        factory = _mock_session_factory([])
        result = get_recent_values("Unknown", "points", window=10, session_factory=factory)
        assert result == []


class TestComputeProjection:
    def test_mean_of_10_games(self):
        values = [20.0] * 10
        factory = _mock_session_factory(list(reversed(values)))
        result = compute_projection("Player", "points", window=10, session_factory=factory)
        assert result == pytest.approx(20.0)

    def test_none_when_no_data(self):
        factory = _mock_session_factory([])
        result = compute_projection("Player", "points", window=10, session_factory=factory)
        assert result is None

    def test_correct_mean(self):
        # 5 values: mean = 22.0
        factory = _mock_session_factory(list(reversed([20.0, 22.0, 24.0, 21.0, 23.0])))
        result = compute_projection("Player", "points", window=5, session_factory=factory)
        assert result == pytest.approx(22.0)


class TestComputeCV:
    def test_cv_of_consistent_performer(self):
        # Same value every game → std=0 → CV=0
        values = [20.0] * 10
        factory = _mock_session_factory(list(reversed(values)))
        result = compute_cv("Player", "points", window=10, session_factory=factory)
        assert result == pytest.approx(0.0)

    def test_cv_none_when_insufficient_data(self):
        factory = _mock_session_factory([20.0])  # only 1 game
        result = compute_cv("Player", "points", window=10, session_factory=factory)
        assert result is None

    def test_cv_none_when_mean_is_zero(self):
        factory = _mock_session_factory([0.0, 0.0, 0.0])
        result = compute_cv("Player", "blocks", window=10, session_factory=factory)
        assert result is None

    def test_cv_below_020_threshold(self):
        # Low variance: values tightly around 20
        values = [19.5, 20.0, 20.5, 19.8, 20.2, 20.1, 19.9, 20.3, 20.0, 19.7]
        factory = _mock_session_factory(list(reversed(values)))
        result = compute_cv("Player", "points", window=10, session_factory=factory)
        assert result is not None
        assert result < 0.20

    def test_cv_above_020_high_variance(self):
        # High variance
        values = [5.0, 30.0, 5.0, 35.0, 5.0, 30.0, 5.0, 35.0, 5.0, 30.0]
        factory = _mock_session_factory(list(reversed(values)))
        result = compute_cv("Player", "points", window=10, session_factory=factory)
        assert result is not None
        assert result > 0.20
