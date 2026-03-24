"""
Ingest player box scores from nba_api for historical stat tracking.

These stats feed into the CV / rolling projection calculations.
"""

import datetime
import logging
from typing import List

from nba_api.stats.endpoints import playergamelogs
from nba_api.stats.library.parameters import SeasonAll

from src.models import PlayerStat, get_session_factory

logger = logging.getLogger(__name__)

# Stat columns we care about
STAT_TYPES = ["PTS", "AST", "REB", "STL", "BLK", "TOV", "FG3M"]

# Map nba_api column name → our prop_type label
COL_MAP = {
    "PTS": "points",
    "AST": "assists",
    "REB": "rebounds",
    "STL": "steals",
    "BLK": "blocks",
    "TOV": "turnovers",
    "FG3M": "threes",
}


def fetch_player_game_logs(season: str = "2024-25") -> List[dict]:
    """Return all player game logs for *season*."""
    logger.info("Fetching player game logs for season %s", season)
    logs = playergamelogs.PlayerGameLogs(season_nullable=season)
    df = logs.get_data_frames()[0]
    return df.to_dict(orient="records")


def ingest_box_scores(season: str = "2024-25", session_factory=None) -> None:
    """Upsert player stat rows from box-score game logs."""
    if session_factory is None:
        session_factory = get_session_factory()

    rows = fetch_player_game_logs(season)
    inserted = 0

    with session_factory() as session:
        for row in rows:
            game_id = str(row.get("GAME_ID", ""))
            player_name = row.get("PLAYER_NAME", "")
            team = row.get("TEAM_ABBREVIATION", "")
            raw_date = row.get("GAME_DATE", "")
            try:
                game_date = datetime.datetime.strptime(raw_date, "%Y-%m-%dT%H:%M:%S").date()
            except (ValueError, TypeError):
                game_date = datetime.date.today()

            minutes_str = row.get("MIN", "0")
            try:
                minutes = float(str(minutes_str).split(":")[0])
            except (ValueError, TypeError):
                minutes = 0.0

            for col, stat_type in COL_MAP.items():
                value = row.get(col)
                if value is None:
                    continue
                try:
                    value = float(value)
                except (ValueError, TypeError):
                    continue

                existing = (
                    session.query(PlayerStat)
                    .filter_by(game_id=game_id, player_name=player_name, stat_type=stat_type)
                    .first()
                )
                if existing:
                    existing.value = value
                else:
                    session.add(
                        PlayerStat(
                            game_id=game_id,
                            game_date=game_date,
                            player_name=player_name,
                            team=team,
                            stat_type=stat_type,
                            value=value,
                            minutes_played=minutes,
                        )
                    )
                    inserted += 1

        session.commit()

    logger.info("Box score ingest complete — %d new stat rows", inserted)
