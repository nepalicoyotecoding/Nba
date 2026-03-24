"""Unit tests for correlation guardrails."""

import pytest
from src.analysis.correlation import flag_same_team_correlations, is_blowout_risk


class TestBlowoutRisk:
    def test_spread_above_threshold_is_blowout(self):
        assert is_blowout_risk(13.0) is True

    def test_spread_at_threshold_is_blowout(self):
        # threshold is 12.5; 12.6 > 12.5 → True
        assert is_blowout_risk(12.6) is True

    def test_spread_at_threshold_exactly_is_not_blowout(self):
        # exactly 12.5 is NOT strictly greater than 12.5
        assert is_blowout_risk(12.5) is False

    def test_spread_below_threshold_is_not_blowout(self):
        assert is_blowout_risk(7.0) is False

    def test_negative_spread_uses_abs(self):
        assert is_blowout_risk(-14.0) is True

    def test_none_spread_is_not_blowout(self):
        assert is_blowout_risk(None) is False


class TestSameTeamCorrelations:
    def _make_prop(self, pid, game_id, team, tier, player_name="Player"):
        return {
            "id": pid,
            "game_id": game_id,
            "team": team,
            "tier": tier,
            "player_name": player_name,
        }

    def test_two_tier_a_same_team_flagged(self):
        props = [
            self._make_prop(1, "G1", "LAL", "A", "LeBron"),
            self._make_prop(2, "G1", "LAL", "A", "AD"),
        ]
        result = flag_same_team_correlations(props)
        flagged = [p for p in result if p["same_team_corr_flag"]]
        assert len(flagged) == 2

    def test_single_tier_a_not_flagged(self):
        props = [self._make_prop(1, "G1", "LAL", "A", "LeBron")]
        result = flag_same_team_correlations(props)
        assert result[0]["same_team_corr_flag"] is False

    def test_tier_c_not_flagged_even_when_stacked(self):
        props = [
            self._make_prop(1, "G1", "LAL", "C", "LeBron"),
            self._make_prop(2, "G1", "LAL", "C", "AD"),
        ]
        result = flag_same_team_correlations(props)
        assert all(not p["same_team_corr_flag"] for p in result)

    def test_different_teams_not_flagged(self):
        props = [
            self._make_prop(1, "G1", "LAL", "A", "LeBron"),
            self._make_prop(2, "G1", "BOS", "A", "Tatum"),
        ]
        result = flag_same_team_correlations(props)
        assert all(not p["same_team_corr_flag"] for p in result)

    def test_mixed_tiers_flagged_correctly(self):
        props = [
            self._make_prop(1, "G1", "LAL", "A", "LeBron"),
            self._make_prop(2, "G1", "LAL", "B", "AD"),
            self._make_prop(3, "G1", "LAL", "C", "Reaves"),  # Tier C, should NOT flag
        ]
        result = flag_same_team_correlations(props)
        by_id = {p["id"]: p for p in result}
        assert by_id[1]["same_team_corr_flag"] is True
        assert by_id[2]["same_team_corr_flag"] is True
        assert by_id[3]["same_team_corr_flag"] is False
