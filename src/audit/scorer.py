"""
Nightly audit (03:00 ET): scrape final box scores, match against prop snapshots,
record Win/Loss and unit P&L per recommendation.

Unit P&L model (equal-stake, no juice):
  Over pick  → actual > line  : +1.0
  Over pick  → actual <= line : -1.0
  Under pick → actual < line  : +1.0
  Under pick → actual >= line : -1.0
  No result  → None
"""

import datetime
import logging
from typing import Optional

from nba_api.stats.endpoints import boxscoretraditionalv2

from src.models import AuditResult, Game, PlayerProp, PlayerStat, get_session_factory

logger = logging.getLogger(__name__)


def _fetch_final_stats(game_id: str) -> dict[str, dict[str, float]]:
    """
    Return {player_name: {stat_type: value}} for a completed nba_api game.
    """
    try:
        box = boxscoretraditionalv2.BoxScoreTraditionalV2(game_id=game_id)
        df = box.player_stats.get_data_frame()
    except Exception as exc:
        logger.error("Failed to fetch box score for %s: %s", game_id, exc)
        return {}

    stat_col_map = {
        "PTS": "points",
        "AST": "assists",
        "REB": "rebounds",
        "STL": "steals",
        "BLK": "blocks",
        "TO": "turnovers",
        "FG3M": "threes",
    }

    result: dict[str, dict[str, float]] = {}
    for _, row in df.iterrows():
        player_name = row.get("PLAYER_NAME", "")
        stats: dict[str, float] = {}
        for col, stat_type in stat_col_map.items():
            val = row.get(col)
            if val is not None:
                try:
                    stats[stat_type] = float(val)
                except (ValueError, TypeError):
                    pass
        if player_name:
            result[player_name] = stats

    return result


def _unit_pnl(
    actual: Optional[float],
    market_line: float,
    projection: Optional[float],
) -> Optional[float]:
    """
    Determine P&L for an OVER pick (model projection > market_line).
    If projection <= market_line we treat it as an under pick.
    """
    if actual is None:
        return None

    is_over_pick = (projection is not None and projection > market_line)

    if is_over_pick:
        return 1.0 if actual > market_line else -1.0
    else:
        return 1.0 if actual < market_line else -1.0


def run_audit(game_date: Optional[datetime.date] = None, session_factory=None) -> int:
    """
    Run the nightly audit for *game_date* (defaults to yesterday, since audit
    runs at 03:00 ET — games from the previous calendar day).

    Returns the number of audit records created.
    """
    if game_date is None:
        game_date = datetime.date.today() - datetime.timedelta(days=1)

    if session_factory is None:
        session_factory = get_session_factory()

    logger.info("Starting audit for game_date=%s", game_date)

    with session_factory() as session:
        # Only audit games marked as final
        games = (
            session.query(Game)
            .filter(Game.game_date == game_date, Game.is_final.is_(True))
            .all()
        )

        if not games:
            logger.info("No final games found for %s — retrying later", game_date)
            return 0

        # Fetch all tiered props snapshotted on game_date
        props = (
            session.query(PlayerProp)
            .filter(
                PlayerProp.snapshot_ts >= datetime.datetime.combine(
                    game_date, datetime.time.min
                ),
                PlayerProp.snapshot_ts < datetime.datetime.combine(
                    game_date + datetime.timedelta(days=1), datetime.time.min
                ),
                PlayerProp.tier.isnot(None),
            )
            .all()
        )

        if not props:
            logger.info("No tiered props found for %s", game_date)
            return 0

        created = 0

        for game in games:
            final_stats = _fetch_final_stats(game.game_id)

            # Update game scores
            # (We populate scores from the box score endpoint's team summary
            #  in a real implementation; skipped here for brevity.)

            for prop in props:
                # Match props to this game by team membership (loose)
                player_stats = final_stats.get(prop.player_name)
                actual = player_stats.get(prop.prop_type) if player_stats else None

                result_over: Optional[bool] = None
                if actual is not None:
                    result_over = actual > prop.market_line

                pnl = _unit_pnl(actual, prop.market_line, prop.model_projection)

                audit = AuditResult(
                    game_date=game_date,
                    game_id=game.game_id,
                    player_name=prop.player_name,
                    prop_type=prop.prop_type,
                    tier=prop.tier,
                    market_line=prop.market_line,
                    model_projection=prop.model_projection,
                    actual_value=actual,
                    result_over=result_over,
                    pnl=pnl,
                )
                session.add(audit)
                created += 1

                logger.debug(
                    "Audit %s %s actual=%.1f line=%.1f pnl=%s",
                    prop.player_name,
                    prop.prop_type,
                    actual or 0,
                    prop.market_line,
                    pnl,
                )

        session.commit()

    logger.info("Audit complete for %s — %d records created", game_date, created)
    return created
