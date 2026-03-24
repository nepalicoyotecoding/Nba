"""Central configuration loaded from environment variables."""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Database
    DATABASE_URL: str = os.environ.get(
        "DATABASE_URL",
        "postgresql://nba_user:nba_pass@localhost:5432/nba_analytics",
    )

    # The Odds API
    ODDS_API_KEY: str = os.environ.get("ODDS_API_KEY", "")
    ODDS_API_BASE_URL: str = os.environ.get(
        "ODDS_API_BASE_URL", "https://api.the-odds-api.com/v4"
    )

    # BallDontLie
    BALLDONTLIE_API_KEY: str = os.environ.get("BALLDONTLIE_API_KEY", "")
    BALLDONTLIE_BASE_URL: str = os.environ.get(
        "BALLDONTLIE_BASE_URL", "https://api.balldontlie.io/v1"
    )

    # Analytics thresholds
    TIER_A_EDGE_MIN: float = float(os.environ.get("TIER_A_EDGE_MIN", "0.15"))
    TIER_A_CV_MAX: float = float(os.environ.get("TIER_A_CV_MAX", "0.20"))
    TIER_B_EDGE_MIN: float = float(os.environ.get("TIER_B_EDGE_MIN", "0.10"))
    BLOWOUT_SPREAD_THRESHOLD: float = float(
        os.environ.get("BLOWOUT_SPREAD_THRESHOLD", "12.5")
    )
    ROLLING_WINDOW: int = int(os.environ.get("ROLLING_WINDOW", "10"))

    # Scheduler
    SCHEDULER_TIMEZONE: str = os.environ.get("SCHEDULER_TIMEZONE", "America/New_York")


config = Config()
