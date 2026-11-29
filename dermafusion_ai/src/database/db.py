"""Database engine, session management, and initialization for DermaFusion AI."""

from __future__ import annotations

import sys
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

# Import Base and all models so that create_all() is aware of them.
from src.database.models import (  # noqa: F401
    Base,
    AuditEvent,
    AppointmentRequest,
    ClinicianNote,
    ConsentRecord,
    FollowUpObservation,
    ImageRecord,
    ModelMetadata,
    Patient,
    PredictionRun,
    SymptomRecord,
    TreatmentHistory,
    Visit,
)
from src.utils.logging_config import logger

# Lazy import of config to avoid circular imports during early startup
import config as cfg


def _enable_sqlite_wal(dbapi_connection, connection_record):
    """Enable WAL mode and foreign-key enforcement for every SQLite connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


_engine: Engine | None = None
_SessionLocal: sessionmaker | None = None


def get_engine(database_url: str | None = None) -> Engine:
    """Return the (singleton) SQLAlchemy engine.

    Parameters
    ----------
    database_url:
        Override the URL from config (useful in tests).
    """
    global _engine
    if _engine is not None:
        return _engine

    url = database_url or cfg.DATABASE_URL
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    _engine = create_engine(url, connect_args=connect_args, echo=False)

    if url.startswith("sqlite"):
        event.listen(_engine, "connect", _enable_sqlite_wal)

    logger.info("Database engine created: %s", url.split("@")[-1])  # hide credentials
    return _engine


def get_session_factory(engine: Engine | None = None) -> sessionmaker:
    """Return the (singleton) session factory."""
    global _SessionLocal
    if _SessionLocal is not None:
        return _SessionLocal
    _engine = engine or get_engine()
    _SessionLocal = sessionmaker(bind=_engine, autocommit=False, autoflush=False)
    return _SessionLocal


def get_session() -> Session:
    """Return a new transactional database session."""
    factory = get_session_factory()
    return factory()


@contextmanager
def get_session_context() -> Generator[Session, None, None]:
    """Provide a transactional database session context."""
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db(database_url: str | None = None) -> None:
    """Create all tables if they do not already exist."""
    engine = get_engine(database_url)
    Base.metadata.create_all(engine)
    logger.info("Database schema initialised (create_all completed).")


def dispose_engine() -> None:
    """Dispose the singleton engine.  Used in tests to reset state."""
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
        _engine = None
        _SessionLocal = None
