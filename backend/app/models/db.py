from __future__ import annotations
import os
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase


class Base(DeclarativeBase):
    pass


def get_database_url() -> str:
    # Prefer Postgres via env; fallback to local SQLite for dev
    return os.getenv(
        "DATABASE_URL",
        "sqlite+pysqlite:///./ai_review_dev.db"
    )


_engine = create_engine(
    get_database_url(),
    echo=False,
    future=True
)

SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False, future=True)


def get_db() -> Generator:
    """FastAPI dependency-style session provider."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables."""
    # Import models to ensure they are registered
    from . import orm  # noqa: F401
    Base.metadata.create_all(bind=_engine)
