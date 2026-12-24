"""Taifa Analytics — Database configuration layer.

SQLAlchemy 2.0 style engine + session management backed by SQLite for local
development. Production deployments switch ``DATABASE_URL`` to PostgreSQL via
the environment variable without touching application code.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Final

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# --------------------------------------------------------------------------- #
# Connection string resolution
# --------------------------------------------------------------------------- #
_PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[2]
_DATA_DIR: Final[Path] = _PROJECT_ROOT / "data"
_DB_PATH: Final[Path] = _DATA_DIR / "taifa.db"

_ENV_URL: str | None = os.getenv("TAIFA_DATABASE_URL")

if _ENV_URL:
    DATABASE_URL: Final[str] = _ENV_URL
else:
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    DATABASE_URL = f"sqlite:///{_DB_PATH.as_posix()}"

# --------------------------------------------------------------------------- #
# Engine & session factory
# --------------------------------------------------------------------------- #
_connect_args: dict[str, bool] = (
    {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
)

engine: Engine = create_engine(
    DATABASE_URL,
    echo=os.getenv("TAIFA_SQL_ECHO", "false").lower() == "true",
    future=True,
    connect_args=_connect_args,
)

SessionLocal: Final[sessionmaker[Session]] = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    class_=Session,
)


class Base(DeclarativeBase):
    """Declarative base shared by every ORM model in the project."""


def init_db() -> None:
    """Create all tables registered against :class:`Base`.

    Imports are performed lazily inside the function so that ``database.py``
    can be loaded before the model modules exist (avoids circular imports).
    """
    from src.models import entities  # noqa: F401  (registers models with Base)

    Base.metadata.create_all(bind=engine)


def get_session():
    """FastAPI dependency yielding a transactional session per request."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


if __name__ == "__main__":
    print(f"DATABASE_URL = {DATABASE_URL}")
    print(f"Engine dialect = {engine.dialect.name}")
    print("DB config OK")
