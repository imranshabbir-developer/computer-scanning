"""Create PostgreSQL database if missing, then create ORM tables."""

from __future__ import annotations

import sys

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

from ddp.core.config import settings
from ddp.core.logging import setup_logging, get_logger
from ddp.storage.database import init_db

setup_logging(settings.log_level)
logger = get_logger(__name__)


def ensure_database() -> None:
    conn = psycopg2.connect(
        dbname="postgres",
        user=settings.postgres_user,
        password=settings.postgres_password,
        host=settings.postgres_host,
        port=settings.postgres_port,
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (settings.postgres_db,))
    exists = cur.fetchone()
    if not exists:
        cur.execute(f'CREATE DATABASE "{settings.postgres_db}"')
        logger.info("created database %s", settings.postgres_db)
    else:
        logger.info("database %s already exists", settings.postgres_db)
    cur.close()
    conn.close()


def main() -> int:
    try:
        ensure_database()
        init_db()
        logger.info("tables ready")
        return 0
    except Exception as exc:  # noqa: BLE001
        logger.error("init failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
