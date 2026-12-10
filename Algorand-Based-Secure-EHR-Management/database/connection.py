"""Small PostgreSQL connection helper for the research prototype."""
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

import psycopg2
from psycopg2.extensions import connection


def connect() -> connection:
    """Open a PostgreSQL connection from DATABASE_URL or PG* variables."""
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return psycopg2.connect(database_url, connect_timeout=5)
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        dbname=os.getenv("POSTGRES_DB", "ehr_research"),
        user=os.getenv("POSTGRES_USER", "ehr_app"),
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5,
    )


@contextmanager
def get_connection() -> Iterator[connection]:
    """Yield a connection and commit on success or roll back on failure."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def check_database() -> bool:
    """Return True when a simple PostgreSQL query succeeds."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")
            return cursor.fetchone() == (1,)
