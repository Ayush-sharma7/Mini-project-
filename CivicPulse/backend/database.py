"""SQLite database management and schema migrations for CivicPulse."""

from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
from typing import Iterator

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE_PATH = BASE_DIR / "database" / "civicpulse.db"


def get_database_path() -> Path:
    """Resolve the SQLite database path from environment or default location."""
    configured = os.environ.get("CIVICPULSE_DB_PATH")
    if configured:
        return Path(configured)
    return DEFAULT_DATABASE_PATH


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Create a configured SQLite connection with Row factory and WAL mode."""
    target = db_path or get_database_path()
    connection = sqlite3.connect(target, timeout=30.0)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL;")
    return connection


@contextmanager
def db_session(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager that yields a SQLite connection and always closes it."""
    connection = get_connection(db_path)
    try:
        yield connection
    finally:
        connection.close()


def _ensure_column(
    connection: sqlite3.Connection,
    table: str,
    column: str,
    definition: str,
) -> None:
    """Add a column to an existing SQLite table if it does not already exist."""
    existing = {
        row["name"]
        for row in connection.execute(f"PRAGMA table_info({table})").fetchall()
    }
    if column not in existing:
        connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def initialize_database(db_path: Path | None = None) -> Path:
    """Initialize the CivicPulse SQLite schema and apply safe migrations."""
    target = db_path or get_database_path()
    target.parent.mkdir(parents=True, exist_ok=True)

    with db_session(target) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint TEXT NOT NULL,
                department TEXT NOT NULL,
                urgency TEXT NOT NULL,
                department_confidence REAL,
                urgency_confidence REAL,
                department_alternatives TEXT,
                urgency_alternatives TEXT,
                location TEXT,
                location_type TEXT,
                possible_safety_hazard INTEGER DEFAULT 0,
                matched_safety_phrases TEXT,
                review_required INTEGER DEFAULT 1,
                review_reasons TEXT,
                status TEXT DEFAULT 'Pending human review',
                reviewer_notes TEXT,
                reviewed_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Safely migrate older databases without losing existing rows
        _ensure_column(connection, "complaints", "department_alternatives", "TEXT")
        _ensure_column(connection, "complaints", "urgency_alternatives", "TEXT")
        _ensure_column(connection, "complaints", "reviewer_notes", "TEXT")
        _ensure_column(connection, "complaints", "reviewed_at", "TIMESTAMP")
        _ensure_column(connection, "complaints", "gps_latitude", "REAL")
        _ensure_column(connection, "complaints", "gps_longitude", "REAL")
        _ensure_column(connection, "complaints", "gps_accuracy_m", "REAL")

        connection.commit()

    return target


if __name__ == "__main__":
    path = initialize_database()
    print("CivicPulse database initialized successfully!")
    print("Database location:", path)
