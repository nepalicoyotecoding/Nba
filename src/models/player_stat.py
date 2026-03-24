"""Historical player game-log stats for projection and CV calculation."""

import datetime
from sqlalchemy import Date, Float, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class PlayerStat(Base):
    """Single-game stat line for a player (box score)."""

    __tablename__ = "player_stats"
    __table_args__ = (
        UniqueConstraint("game_id", "player_name", "stat_type",
                         name="uq_player_game_stat"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    game_id: Mapped[str] = mapped_column(String(20), nullable=False)
    game_date: Mapped[datetime.date] = mapped_column(Date, nullable=False, index=True)
    player_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    team: Mapped[str] = mapped_column(String(50), nullable=False)
    stat_type: Mapped[str] = mapped_column(String(50), nullable=False)  # points, assists…
    value: Mapped[float] = mapped_column(Float, nullable=False)
    minutes_played: Mapped[float | None] = mapped_column(Float)
    usage_rate: Mapped[float | None] = mapped_column(Float)

    def __repr__(self) -> str:
        return f"<PlayerStat {self.player_name} {self.stat_type}={self.value} {self.game_date}>"
