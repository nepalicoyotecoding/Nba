"""
Analytics engine — orchestrates projection, edge, CV, tiering,
and correlation guardrails for all open player props.

Called hourly by the scheduler.
"""

import datetime
import logging
from typing import Optional

from src.analysis.correlation import flag_same_team_correlations, is_blowout_risk
from src.analysis.edge import calculate_edge
from src.analysis.projections import compute_cv, compute_projection
from src.analysis.tiering import assign_tier
from src.config import config
from src.ingest.injuries import get_injured_players
from src.models import Game, PlayerProp, get_session_factory

logger = logging.getLogger(__name__)


def _get_game_spread(game_id: str, session) -> Optional[float]:
    """Look up the market spread for a game_id stored via the schedule ingest."""
    # Props ingested via The Odds API use an "ODDS_<event_id>" game_id.
    # Games ingested via nba_api use the nba_api game_id.
    # We try a loose prefix match.
    game = (
        session.query(Game)
        .filter(Game.game_id == game_id)
        .first()
    )
    if game:
        return game.market_spread
    return None


def run_analysis(game_date: Optional[datetime.date] = None, session_factory=None) -> int:
    """
    Analyse all un-analysed PlayerProp rows for *game_date* (defaults today).

    For each prop:
      1. Skip if the player is on the injury report (Out/Doubtful).
      2. Compute rolling projection and CV from historical box scores.
      3. Calculate edge.
      4. Assign tier.
      5. Check blowout risk.
    Then apply same-team correlation flags across the full set.

    Returns the number of props updated.
    """
    if game_date is None:
        game_date = datetime.date.today()

    if session_factory is None:
        session_factory = get_session_factory()

    injured = get_injured_players(session_factory)
    logger.info(
        "Analysis run for %s — %d injured players on exclusion list",
        game_date,
        len(injured),
    )

    with session_factory() as session:
        # Fetch all props snapshotted today that haven't been tiered yet
        props = (
            session.query(PlayerProp)
            .filter(
                PlayerProp.snapshot_ts >= datetime.datetime.combine(
                    game_date, datetime.time.min
                ),
                PlayerProp.snapshot_ts < datetime.datetime.combine(
                    game_date + datetime.timedelta(days=1), datetime.time.min
                ),
            )
            .all()
        )

        if not props:
            logger.info("No props found for %s — nothing to analyse", game_date)
            return 0

        prop_dicts: list[dict] = []

        for prop in props:
            if prop.player_name in injured:
                logger.debug("Skipping %s — on injury report", prop.player_name)
                continue

            projection = compute_projection(
                prop.player_name, prop.prop_type, session_factory=session_factory
            )
            cv = compute_cv(
                prop.player_name, prop.prop_type, session_factory=session_factory
            )

            edge = None
            tier = None
            if projection is not None:
                edge = calculate_edge(projection, prop.market_line)
                tier = assign_tier(edge, cv)

            spread = _get_game_spread(prop.game_id, session)
            blowout = is_blowout_risk(spread)

            prop.model_projection = projection
            prop.edge = edge
            prop.cv = cv
            prop.tier = tier
            prop.blowout_risk = blowout

            prop_dicts.append(
                {
                    "id": prop.id,
                    "game_id": prop.game_id,
                    "team": prop.team,
                    "player_name": prop.player_name,
                    "tier": tier,
                    "same_team_corr_flag": False,
                }
            )

            logger.debug(
                "%s %s — line=%.1f proj=%.2f edge=%s cv=%s tier=%s blowout=%s",
                prop.player_name,
                prop.prop_type,
                prop.market_line,
                projection or 0,
                f"{edge:.3f}" if edge is not None else "N/A",
                f"{cv:.3f}" if cv is not None else "N/A",
                tier or "—",
                blowout,
            )

        # Apply same-team correlation flags
        flagged = flag_same_team_correlations(prop_dicts)
        flag_map = {p["id"]: p["same_team_corr_flag"] for p in flagged}

        for prop in props:
            if prop.id in flag_map:
                prop.same_team_corr_flag = flag_map[prop.id]

        session.commit()

    updated = len(prop_dicts)
    logger.info("Analysis complete — %d props evaluated for %s", updated, game_date)
    return updated


def get_slate(
    game_date: Optional[datetime.date] = None,
    tiers: tuple[str, ...] = ("A", "B"),
    session_factory=None,
) -> list[PlayerProp]:
    """
    Return all analysed props for *game_date* filtered by *tiers*,
    sorted by edge descending.
    """
    if game_date is None:
        game_date = datetime.date.today()
    if session_factory is None:
        session_factory = get_session_factory()

    with session_factory() as session:
        props = (
            session.query(PlayerProp)
            .filter(
                PlayerProp.snapshot_ts >= datetime.datetime.combine(
                    game_date, datetime.time.min
                ),
                PlayerProp.tier.in_(tiers),
            )
            .order_by(PlayerProp.edge.desc())
            .all()
        )
        # Expunge so objects survive session close
        session.expunge_all()

    return props
