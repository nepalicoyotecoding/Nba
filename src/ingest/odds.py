"""
Ingest player prop odds from The Odds API.

Called hourly to refresh lines and trigger re-analysis.
"""

import datetime
import logging

import requests

from src.config import config
from src.models import PlayerProp, get_session_factory

logger = logging.getLogger(__name__)

# Map Odds API market key → our prop_type label
MARKET_MAP = {
    "player_points": "points",
    "player_assists": "assists",
    "player_rebounds": "rebounds",
    "player_threes": "threes",
    "player_steals": "steals",
    "player_blocks": "blocks",
}


def fetch_player_props(event_id: str) -> list[dict]:
    """Fetch all player prop markets for a single game event."""
    if not config.ODDS_API_KEY:
        logger.warning("ODDS_API_KEY not set — skipping props fetch for %s", event_id)
        return []

    markets = ",".join(MARKET_MAP.keys())
    url = f"{config.ODDS_API_BASE_URL}/sports/basketball_nba/events/{event_id}/odds"
    params = {
        "apiKey": config.ODDS_API_KEY,
        "regions": "us",
        "markets": markets,
        "oddsFormat": "american",
    }

    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.error("Props fetch failed for event %s: %s", event_id, exc)
        return []

    return resp.json().get("bookmakers", [])


def fetch_todays_event_ids() -> list[dict]:
    """Return list of {event_id, home_team, away_team} for today's NBA games."""
    if not config.ODDS_API_KEY:
        return []

    url = f"{config.ODDS_API_BASE_URL}/sports/basketball_nba/events"
    params = {"apiKey": config.ODDS_API_KEY, "dateFormat": "iso"}

    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.error("Event list fetch failed: %s", exc)
        return []

    today = datetime.date.today().isoformat()
    events = []
    for ev in resp.json():
        if ev.get("commence_time", "").startswith(today):
            events.append(
                {
                    "event_id": ev["id"],
                    "home_team": ev.get("home_team", ""),
                    "away_team": ev.get("away_team", ""),
                }
            )
    return events


def ingest_props(session_factory=None) -> None:
    """Snapshot current player prop lines into the DB."""
    if session_factory is None:
        session_factory = get_session_factory()

    events = fetch_todays_event_ids()
    if not events:
        logger.info("No events found — skipping props ingest")
        return

    snapshot_ts = datetime.datetime.utcnow()
    inserted = 0

    with session_factory() as session:
        for event in events:
            event_id = event["event_id"]
            home = event["home_team"]
            away = event["away_team"]
            game_id = f"ODDS_{event_id}"

            bookmakers = fetch_player_props(event_id)
            if not bookmakers:
                continue

            # Use the first bookmaker that has data
            bookmaker = bookmakers[0]
            for market in bookmaker.get("markets", []):
                market_key = market.get("key", "")
                prop_type = MARKET_MAP.get(market_key)
                if not prop_type:
                    continue

                for outcome in market.get("outcomes", []):
                    player_name = outcome.get("description", outcome.get("name", ""))
                    line = outcome.get("point")
                    if line is None:
                        continue

                    # Determine team (rough heuristic — refined during analysis)
                    team = home  # placeholder; analysis layer reconciles

                    session.add(
                        PlayerProp(
                            game_id=game_id,
                            player_name=player_name,
                            team=team,
                            prop_type=prop_type,
                            market_line=float(line),
                            snapshot_ts=snapshot_ts,
                        )
                    )
                    inserted += 1

        session.commit()

    logger.info("Props ingest complete — %d prop lines captured", inserted)
