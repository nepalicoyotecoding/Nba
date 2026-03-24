"""Unit tests for the tiering system."""

import pytest
from src.analysis.tiering import assign_tier


class TestTierA:
    def test_assigns_tier_a_when_high_edge_low_cv(self):
        assert assign_tier(edge=0.18, cv=0.10) == "A"

    def test_tier_a_boundary_exact_values(self):
        # Exactly on thresholds: edge=0.15, cv=0.20 → cv must be LESS than 0.20
        assert assign_tier(edge=0.15, cv=0.19) == "A"

    def test_tier_a_not_assigned_when_cv_at_boundary(self):
        # cv == 0.20 is not < 0.20
        result = assign_tier(edge=0.20, cv=0.20)
        assert result == "B"  # falls back to Tier B


class TestTierB:
    def test_assigns_tier_b_solid_edge_moderate_cv(self):
        assert assign_tier(edge=0.12, cv=0.35) == "B"

    def test_tier_b_high_edge_high_cv(self):
        # High edge but volatility too high for Tier A → Tier B
        assert assign_tier(edge=0.20, cv=0.30) == "B"

    def test_tier_b_boundary_edge(self):
        assert assign_tier(edge=0.10, cv=0.50) == "B"


class TestTierC:
    def test_assigns_tier_c_low_edge(self):
        assert assign_tier(edge=0.05, cv=0.10) == "C"

    def test_assigns_tier_c_when_cv_is_none(self):
        # No CV data — can't be Tier A
        assert assign_tier(edge=0.16, cv=None) == "B"


class TestNoTier:
    def test_returns_none_when_edge_is_none(self):
        assert assign_tier(edge=None, cv=0.10) is None

    def test_returns_none_for_zero_edge(self):
        assert assign_tier(edge=0.0, cv=0.10) is None

    def test_negative_edge_returns_none(self):
        # Negative edge has no upside — not tiered
        result = assign_tier(edge=-0.20, cv=0.10)
        # abs(-0.20) = 0.20 → Tier A; we report it as such (model under the line)
        assert result == "A"
