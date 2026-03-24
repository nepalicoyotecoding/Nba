"""Player prop models — market lines and model projections."""

import datetime
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class PlayerProp(Base):
    """Market line for a single player prop on a given game date."""

    __tablename__ = "player_props"
    __table_args__ = (
        UniqueConstraint("game_id", "player_name", "prop_type", "snapshot_ts",
                         name="uq_prop_snapshot"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    game_id: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    player_name: Mapped[str] = mapped_column(String(100), nullable=False)
    team: Mapped[str] = mapped_column(String(50), nullable=False)
    prop_type: Mapped[str] = mapped_column(String(50), nullable=False)  # e.g. "points"
    market_line: Mapped[float] = mapped_column(Float, nullable=False)
    model_projection: Mapped[float | None] = mapped_column(Float)
    # Derived analytics
    edge: Mapped[float | None] = mapped_column(Float)          # (proj - line) / line
    cv: Mapped[float | None] = mapped_column(Float)            # std / mean last-10
    tier: Mapped[str | None] = mapped_column(String(1))        # A / B / C
    blowout_risk: Mapped[bool] = mapped_column(default=False)
    same_team_corr_flag: Mapped[bool] = mapped_column(default=False)
    snapshot_ts: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return (
            f"<PlayerProp {self.player_name} {self.prop_type}={self.market_line} "
            f"tier={self.tier} edge={self.edge:.3f if self.edge else 'N/A'}>"
        )
