"""
Ingest today's NBA schedule and opening spreads.

Uses nba_api for the game schedule and The Odds API for market spreads.
"""

import datetime
import logging
from typing import List

import requests
from nba_api.stats.endpoints import scoreboard

from src.config import config
from src.models import Game, get_session_factory

logger = logging.getLogger(__name__)


def fetch_todays_games(game_date: datetime.date | None = None) -> List[dict]:
    """Return a list of game dicts from nba_api for *game_date* (defaults today)."""
    if game_date is None:
        game_date = datetime.date.today()

    date_str = game_date.strftime("%m/%d/%Y")
    logger.info("Fetching schedule for %s", date_str)

    board = scoreboard.Scoreboard(game_date=date_str)
    game_header = board.game_header.get_dict()
    headers = game_header["headers"]
    rows = game_header["data"]

    games = []
    for row in rows:
        row_dict = dict(zip(headers, row))
        games.append(
            {
                "game_id": row_dict["GAME_ID"],
                "game_date": game_date,
                "home_team": row_dict.get("HOME_TEAM_ABBREVIATION", ""),
                "away_team": row_dict.get("VISITOR_TEAM_ABBREVIATION", ""),
            }
        )

    logger.info("Found %d game(s) on %s", len(games), date_str)
    return games


def fetch_spreads(game_date: datetime.date | None = None) -> dict[str, float]:
    """
    Fetch h2h/spread lines from The Odds API.

    Returns {matchup_key: spread} where matchup_key = "{away}@{home}".
    Spread is positive when home is favoured.
    """
    if not config.ODDS_API_KEY:
        logger.warning("ODDS_API_KEY not set — skipping spread fetch")
        return {}

    url = f"{config.ODDS_API_BASE_URL}/sports/basketball_nba/odds"
    params = {
        "apiKey": config.ODDS_API_KEY,
        "regions": "us",
        "markets": "spreads",
        "oddsFormat": "american",
    }

    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.error("Odds API request failed: %s", exc)
        return {}

    spreads: dict[str, float] = {}
    for event in resp.json():
        home = event.get("home_team", "")
        away = event.get("away_team", "")
        for bookmaker in event.get("bookmakers", []):
            for market in bookmaker.get("markets", []):
                if market.get("key") != "spreads":
                    continue
                for outcome in market.get("outcomes", []):
                    if outcome.get("name") == home:
                        key = f"{away}@{home}"
                        spreads[key] = float(outcome.get("point", 0))
                        break
            break  # use first bookmaker only

    return spreads


def ingest_schedule(session_factory=None) -> None:
    """Load today's schedule and opening lines into the DB."""
    if session_factory is None:
        session_factory = get_session_factory()

    games = fetch_todays_games()
    spreads = fetch_spreads()

    with session_factory() as session:
        for g in games:
            matchup_key = f"{g['away_team']}@{g['home_team']}"
            spread = spreads.get(matchup_key)

            existing = session.query(Game).filter_by(game_id=g["game_id"]).first()
            if existing:
                if spread is not None:
                    existing.market_spread = spread
                logger.debug("Game %s already exists — updated spread", g["game_id"])
            else:
                session.add(
                    Game(
                        game_id=g["game_id"],
                        game_date=g["game_date"],
                        home_team=g["home_team"],
                        away_team=g["away_team"],
                        market_spread=spread,
                    )
                )
                logger.info("Inserted game %s", g["game_id"])

        session.commit()
    logger.info("Schedule ingest complete — %d game(s) processed", len(games))
