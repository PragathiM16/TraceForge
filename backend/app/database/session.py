"""Database session and initialization.

SQLAlchemy with create_all-based initialization lets the application start
from a clean database (SQLite by default, PostgreSQL via DATABASE_URL in
Docker Compose). For a production system, use Alembic migrations; this is
documented as a prototype simplification.
"""
from __future__ import annotations

import pathlib
import sqlite3  # noqa: F401  (kept to surface sqlite availability early)

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

DB_URL = settings.DATABASE_URL

# Support explicit :memory: for tests.
if DB_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
    engine = create_engine(DB_URL, connect_args=connect_args, future=True)
else:
    engine = create_engine(DB_URL, pool_pre_ping=True, future=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    from app import models  # noqa: F401  (register models)

    if DB_URL.startswith("sqlite:///./"):
        # Ensure the relative sqlite file lives next to the backend cwd.
        db_path = pathlib.Path(DB_URL.split("sqlite:///./")[1])
        db_path.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
