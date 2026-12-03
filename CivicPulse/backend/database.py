
import sqlite3

from pathlib import Path

base = Path(__file__).resolve().parent.parent
database_path = base / "database" / "civicpulse.db"


def get_connection():
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint TEXT NOT NULL,
            department TEXT NOT NULL,
            urgency TEXT NOT NULL,
            department_confidence REAL,
            urgency_confidence REAL,
            location TEXT,
            location_type TEXT,
            possible_safety_hazard INTEGER DEFAULT 0,
            matched_safety_phrases TEXT,
            review_required INTEGER DEFAULT 1,
            review_reasons TEXT,
            status TEXT DEFAULT 'Pending human review',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


if __name__ == "__main__":
    initialize_database()
    print("CivicPulse database initialized successfully!")
    print("Database location:", database_path)

import sqlite3

from pathlib import Path

base = Path(__file__).resolve().parent.parent
database_path = base / "database" / "civicpulse.db"


def get_connection():
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint TEXT NOT NULL,
            department TEXT NOT NULL,
            urgency TEXT NOT NULL,
            department_confidence REAL,
            urgency_confidence REAL,
            location TEXT,
            location_type TEXT,
            possible_safety_hazard INTEGER DEFAULT 0,
            matched_safety_phrases TEXT,
            review_required INTEGER DEFAULT 1,
            review_reasons TEXT,
            status TEXT DEFAULT 'Pending human review',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


if __name__ == "__main__":
    initialize_database()
    print("CivicPulse database initialized successfully!")
    print("Database location:", database_path)
