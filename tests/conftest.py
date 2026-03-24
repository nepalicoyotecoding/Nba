"""Shared pytest fixtures."""

import pytest


@pytest.fixture
def sample_props():
    """A small list of prop dicts for correlation tests."""
    return [
        {"id": 1, "game_id": "G1", "team": "LAL", "tier": "A", "player_name": "LeBron"},
        {"id": 2, "game_id": "G1", "team": "LAL", "tier": "A", "player_name": "AD"},
        {"id": 3, "game_id": "G1", "team": "BOS", "tier": "A", "player_name": "Tatum"},
        {"id": 4, "game_id": "G2", "team": "GSW", "tier": "B", "player_name": "Curry"},
    ]
