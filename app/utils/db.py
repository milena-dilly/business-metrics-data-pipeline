from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from app.utils.config import Settings


def get_engine(settings: Settings) -> Engine:
    """Create a SQLAlchemy engine for PostgreSQL connections."""

    return create_engine(
        settings.sqlalchemy_database_uri,
        future=True,
        pool_pre_ping=True,
    )
