#!/usr/bin/env python
"""Initialize the DermaFusion AI database.

Run once before starting the application:

    python scripts/initialize_database.py
"""

import sys
from pathlib import Path

# Ensure the project root is on sys.path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config as cfg  # noqa: E402 — triggers directory creation
from src.database.db import get_engine, init_db  # noqa: E402
from src.database.schema import apply_lightweight_migrations  # noqa: E402
from src.utils.logging_config import logger  # noqa: E402


def main() -> None:
    logger.info("Initialising DermaFusion AI database …")
    logger.info("Database URL: %s", cfg.DATABASE_URL)

    engine = get_engine()
    init_db()
    apply_lightweight_migrations(engine)

    logger.info("Database initialised successfully.")
    logger.info("Tables: %s", engine.dialect.get_table_names(engine.connect()))


if __name__ == "__main__":
    main()
