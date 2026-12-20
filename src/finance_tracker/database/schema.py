
from pathlib import Path

from .connection import DATABASE_PATH, get_connection


DEFAULT_CATEGORIES = [
    ("Salary", "income"),
    ("Freelance", "income"),
    ("Business", "income"),
    ("Investment", "income"),
    ("Gift", "income"),
    ("Food", "expense"),
    ("Groceries", "expense"),
    ("Transport", "expense"),
    ("Bills", "expense"),
    ("Education", "expense"),
    ("Healthcare", "expense"),
    ("Entertainment", "expense"),
    ("Shopping", "expense"),
    ("Other", "expense"),
]


def initialize_database(db_path: Path | str = DATABASE_PATH) -> None:
    """
    Create the database tables and insert default categories.

    Existing records are preserved when this function runs again.
    """
    connection = get_connection(db_path)

    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL
                    CHECK (type IN ('income', 'expense')),
                is_default INTEGER NOT NULL DEFAULT 0
                    CHECK (is_default IN (0, 1)),
                UNIQUE (name, type),
                UNIQUE (id, type)
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL
                    CHECK (type IN ('income', 'expense')),
                amount TEXT NOT NULL,
                category_id INTEGER NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                transaction_date TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (category_id, type)
                    REFERENCES categories(id, type)
            );

            
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL,
                category_type TEXT NOT NULL DEFAULT 'expense'
                    CHECK (category_type = 'expense'),
                amount_limit TEXT NOT NULL,
                month INTEGER NOT NULL
                    CHECK (month BETWEEN 1 AND 12),
                year INTEGER NOT NULL
                    CHECK (year >= 2000),

                FOREIGN KEY (category_id, category_type)
                    REFERENCES categories(id, type),

                UNIQUE (category_id, month, year)
            );


            CREATE INDEX IF NOT EXISTS idx_transactions_date
            ON transactions(transaction_date);

            CREATE INDEX IF NOT EXISTS idx_transactions_category
            ON transactions(category_id);
            """
        )

        connection.executemany(
            """
            INSERT OR IGNORE INTO categories (name, type, is_default)
            VALUES (?, ?, 1)
            """,
            DEFAULT_CATEGORIES,
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
