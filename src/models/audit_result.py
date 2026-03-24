"""Nightly audit — tracks Win/Loss/ROI per prop recommendation."""

import datetime
from sqlalchemy import Boolean, Date, DateTime, Float, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class AuditResult(Base):
    """Post-game audit entry linking a PlayerProp snapshot to actual outcome."""

    __tablename__ = "audit_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    game_date: Mapped[datetime.date] = mapped_column(Date, nullable=False, index=True)
    game_id: Mapped[str] = mapped_column(String(20), nullable=False)
    player_name: Mapped[str] = mapped_column(String(100), nullable=False)
    prop_type: Mapped[str] = mapped_column(String(50), nullable=False)
    tier: Mapped[str | None] = mapped_column(String(1))
    market_line: Mapped[float] = mapped_column(Float, nullable=False)
    model_projection: Mapped[float | None] = mapped_column(Float)
    actual_value: Mapped[float | None] = mapped_column(Float)
    # True = actual > line (over hit), False = under hit, None = no result
    result_over: Mapped[bool | None] = mapped_column(Boolean)
    # Simplified unit P&L: +1 win, -1 loss (equal-unit model)
    pnl: Mapped[float | None] = mapped_column(Float)
    audited_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    def __repr__(self) -> str:
        return (
            f"<AuditResult {self.player_name} {self.prop_type} "
            f"actual={self.actual_value} line={self.market_line} pnl={self.pnl}>"
        )
