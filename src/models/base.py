"""SQLAlchemy declarative base and engine factory."""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from src.config import config


class Base(DeclarativeBase):
    pass


def get_engine(url: str | None = None):
    return create_engine(url or config.DATABASE_URL, pool_pre_ping=True)


def get_session_factory(engine=None):
    if engine is None:
        engine = get_engine()
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)
