"""
Ingest injury reports from BallDontLie API (updated 3× daily by scheduler).
"""

import logging

import requests

from src.config import config
from src.models import InjuryReport, get_session_factory

logger = logging.getLogger(__name__)


def fetch_injuries() -> list[dict]:
    """Return current injury list from BallDontLie."""
    if not config.BALLDONTLIE_API_KEY:
        logger.warning("BALLDONTLIE_API_KEY not set — skipping injury fetch")
        return []

    url = f"{config.BALLDONTLIE_BASE_URL}/player_injuries"
    headers = {"Authorization": config.BALLDONTLIE_API_KEY}

    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.error("BallDontLie injury fetch failed: %s", exc)
        return []

    return resp.json().get("data", [])


def ingest_injuries(session_factory=None) -> None:
    """Snapshot current injury report into the DB."""
    if session_factory is None:
        session_factory = get_session_factory()

    records = fetch_injuries()
    if not records:
        logger.info("No injury data returned — skipping")
        return

    inserted = 0
    with session_factory() as session:
        for rec in records:
            player = rec.get("player", {})
            player_name = f"{player.get('first_name', '')} {player.get('last_name', '')}".strip()
            team_info = rec.get("team", {})
            team = team_info.get("abbreviation", "")
            status = rec.get("status", "Unknown")
            description = rec.get("notes", "")

            session.add(
                InjuryReport(
                    player_name=player_name,
                    team=team,
                    status=status,
                    description=description,
                )
            )
            inserted += 1

        session.commit()

    logger.info("Injury ingest complete — %d entries recorded", inserted)


def get_injured_players(session_factory=None) -> set[str]:
    """
    Return the set of player names currently listed as Out or Doubtful,
    sourced from the most-recent injury snapshot.
    """
    if session_factory is None:
        session_factory = get_session_factory()

    out_statuses = {"Out", "Doubtful", "out", "doubtful"}
    with session_factory() as session:
        rows = (
            session.query(InjuryReport.player_name)
            .filter(InjuryReport.status.in_(out_statuses))
            .all()
        )
    return {r[0] for r in rows}
