import sqlite3
from contextlib import contextmanager
from typing import Iterator

from aeroassist_ai.core.config import settings

@contextmanager
def get_connection()-> Iterator[sqlite3.Connection]:
    """Create and manage a SQLite database connection."""

    database_path = settings.database_path

    # Create the database directory if needed
    database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        database_path,
        timeout=10,
    )

    # Return rows as dictionary-like objects
    connection.row_factory = sqlite3.Row

    # Enable foreign key enforcement

    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()