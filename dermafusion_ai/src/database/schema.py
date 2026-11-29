"""Schema initialization and migration helpers.

For this prototype we use SQLAlchemy's ``create_all()`` with explicit
column additions for simple schema evolution.  Before production deployment,
migrate to Alembic for proper revision-tracked migrations.
"""

from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from src.database.models import Base
from src.utils.logging_config import logger


def create_schema(engine: Engine) -> None:
    """Create all tables.  Safe to call multiple times (uses checkfirst=True)."""
    Base.metadata.create_all(engine, checkfirst=True)
    logger.info("Schema creation complete.")


def table_exists(engine: Engine, table_name: str) -> bool:
    """Return True if *table_name* exists in the connected database."""
    return inspect(engine).has_table(table_name)


def apply_lightweight_migrations(engine: Engine) -> None:
    """Apply additive column additions that are safe to run on an existing DB.

    Use this when columns are added between releases and a full Alembic
    migration is not yet set up.  The function is idempotent — it skips
    columns that already exist.
    """
    inspector = inspect(engine)

    # Example: add a column added in a future release
    # _add_column_if_missing(engine, inspector, "patients", "preferred_language", "VARCHAR(50)")

    logger.info("Lightweight migration check complete.")


def _add_column_if_missing(
    engine: Engine,
    inspector,
    table: str,
    column: str,
    col_type: str,
) -> None:
    existing = {c["name"] for c in inspector.get_columns(table)}
    if column not in existing:
        with engine.connect() as conn:
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}"))
            conn.commit()
        logger.info("Added column %s.%s", table, column)
    else:
        logger.debug("Column %s.%s already exists, skipping.", table, column)
