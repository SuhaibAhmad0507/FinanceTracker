
import sqlite3
from pathlib import Path


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Database location
DATABASE_DIR = PROJECT_ROOT / "data"
DATABASE_PATH = DATABASE_DIR / "finance_tracker.db"


def get_connection(db_path: Path | str = DATABASE_PATH) -> sqlite3.Connection:
    """
    Create and return a connection to the SQLite database.

    Args:
        db_path: Optional custom database path.
                 Useful when running automated tests.

    Returns:
        An active SQLite database connection.
    """
    database_path = Path(db_path)

    # Ensure the database directory exists
    database_path.parent.mkdir(parents=True, exist_ok=True)

    # Establish database connection
    connection = sqlite3.connect(database_path, timeout=10)

    # Return rows as dictionary-like objects
    connection.row_factory = sqlite3.Row

    # Enable foreign key constraints
    connection.execute("PRAGMA foreign_keys = ON")

    return connection
