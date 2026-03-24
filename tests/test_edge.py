"""Unit tests for edge calculation."""

import pytest
from src.analysis.edge import calculate_edge


def test_positive_edge():
    # projection 23.0, line 20.0 → edge = 0.15
    assert calculate_edge(23.0, 20.0) == pytest.approx(0.15)


def test_negative_edge():
    # projection 17.0, line 20.0 → edge = -0.15
    assert calculate_edge(17.0, 20.0) == pytest.approx(-0.15)


def test_zero_edge():
    assert calculate_edge(20.0, 20.0) == pytest.approx(0.0)


def test_zero_market_line_returns_none():
    assert calculate_edge(5.0, 0.0) is None


def test_large_edge():
    assert calculate_edge(25.5, 20.0) == pytest.approx(0.275)
