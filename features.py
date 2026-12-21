"""Budget management, spending summaries, and budget alerts."""

import sqlite3
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

DATABASE = Path(__file__).parent / "finance_tracker.db"


def _get_db_connection():
    """Open a SQLite connection to the finance tracker database."""
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_budget_table(connection):
    """Create the budgets table using an existing database connection."""
    connection.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            amount_limit_paisa INTEGER NOT NULL CHECK (amount_limit_paisa > 0),
            month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
            year INTEGER NOT NULL CHECK (year BETWEEN 2000 AND 2100),
            FOREIGN KEY (category_id) REFERENCES categories(id),
            UNIQUE (category_id, month, year)
        )
    """)


def _convert_to_paisa(amount):
    """Convert a PKR amount into integer paisa."""
    try:
        value = Decimal(str(amount))
    except (InvalidOperation, ValueError):
        raise ValueError("Enter a valid amount.")

    if not value.is_finite() or value <= 0:
        raise ValueError("Amount must be greater than zero.")

    if value.as_tuple().exponent < -2:
        raise ValueError("Amount cannot have more than two decimal places.")

    return int((value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _parse_category_id(category_id):
    try:
        return int(category_id)
    except (TypeError, ValueError):
        raise ValueError("Select a valid expense category.")


def _parse_budget_id(budget_id):
    try:
        return int(budget_id)
    except (TypeError, ValueError):
        raise ValueError("Select a valid budget.")


def _validate_month(month):
    try:
        month = int(month)
    except (TypeError, ValueError):
        raise ValueError("Month must be a number between 1 and 12.")

    if not 1 <= month <= 12:
        raise ValueError("Month must be between 1 and 12.")

    return month


def _validate_year(year):
    try:
        year = int(year)
    except (TypeError, ValueError):
        raise ValueError("Year must be a number between 2000 and 2100.")

    if not 2000 <= year <= 2100:
        raise ValueError("Year must be between 2000 and 2100.")

    return year


def _month_key(month, year):
    return f"{year:04d}-{month:02d}"


def _format_paisa(amount_paisa):
    amount = Decimal(amount_paisa) / Decimal("100")
    return f"PKR {amount:,.2f}"


def _fetch_budget(connection, budget_id):
    budget_id = _parse_budget_id(budget_id)
    budget = connection.execute(
        """
        SELECT id, category_id, amount_limit_paisa, month, year
        FROM budgets
        WHERE id = ?
        """,
        (budget_id,)
    ).fetchone()

    if budget is None:
        raise ValueError("Budget not found.")

    return budget


def _sum_budget_spending(connection, budget):
    result = connection.execute(
        """
        SELECT COALESCE(SUM(amount_paisa), 0) AS spent_paisa
        FROM transactions
        WHERE type = 'expense'
          AND category_id = ?
          AND substr(transaction_date, 1, 7) = ?
        """,
        (
            budget["category_id"],
            _month_key(budget["month"], budget["year"])
        )
    ).fetchone()

    return result["spent_paisa"]


def create_budget(category_id, amount_limit, month, year):
    """Create a monthly budget for an expense category and return its id."""
    category_id = _parse_category_id(category_id)
    amount_limit_paisa = _convert_to_paisa(amount_limit)
    month = _validate_month(month)
    year = _validate_year(year)

    connection = _get_db_connection()
    try:
        category = connection.execute(
            "SELECT id FROM categories WHERE id = ? AND type = 'expense'",
            (category_id,)
        ).fetchone()

        if category is None:
            raise ValueError("Select a valid expense category.")

        existing = connection.execute(
            """
            SELECT id FROM budgets
            WHERE category_id = ? AND month = ? AND year = ?
            """,
            (category_id, month, year)
        ).fetchone()

        if existing is not None:
            raise ValueError("A budget already exists for this category and month.")

        try:
            cursor = connection.execute(
                """
                INSERT INTO budgets
                    (category_id, amount_limit_paisa, month, year)
                VALUES (?, ?, ?, ?)
                """,
                (category_id, amount_limit_paisa, month, year)
            )
            connection.commit()
        except sqlite3.IntegrityError:
            raise ValueError("A budget already exists for this category and month.")

        return cursor.lastrowid
    finally:
        connection.close()


def get_budgets(month=None, year=None):
    """Retrieve budgets, optionally filtered by month and/or year."""
    if month is not None:
        month = _validate_month(month)
    if year is not None:
        year = _validate_year(year)

    query = """
        SELECT
            b.id,
            b.category_id,
            c.name AS category,
            b.amount_limit_paisa,
            b.month,
            b.year
        FROM budgets b
        JOIN categories c ON c.id = b.category_id
    """

    conditions = []
    parameters = []

    if month is not None:
        conditions.append("b.month = ?")
        parameters.append(month)

    if year is not None:
        conditions.append("b.year = ?")
        parameters.append(year)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY b.year DESC, b.month DESC, c.name"

    connection = _get_db_connection()
    try:
        return connection.execute(query, parameters).fetchall()
    finally:
        connection.close()


def update_budget(budget_id, amount_limit):
    """Update the spending limit of an existing budget."""
    budget_id = _parse_budget_id(budget_id)
    amount_limit_paisa = _convert_to_paisa(amount_limit)

    connection = _get_db_connection()
    try:
        _fetch_budget(connection, budget_id)
        connection.execute(
            "UPDATE budgets SET amount_limit_paisa = ? WHERE id = ?",
            (amount_limit_paisa, budget_id)
        )
        connection.commit()
    finally:
        connection.close()


def calculate_budget_spending(budget_id):
    """Calculate total spending in paisa for a budget's category and month."""
    connection = _get_db_connection()
    try:
        budget = _fetch_budget(connection, budget_id)
        return _sum_budget_spending(connection, budget)
    finally:
        connection.close()


def calculate_remaining_budget(budget_id):
    """Calculate remaining budget in paisa (negative if overspent)."""
    connection = _get_db_connection()
    try:
        budget = _fetch_budget(connection, budget_id)
        spent_paisa = _sum_budget_spending(connection, budget)
        return budget["amount_limit_paisa"] - spent_paisa
    finally:
        connection.close()


def get_spending_summary(month, year):
    """Return spending and budget status for each relevant expense category."""
    month = _validate_month(month)
    year = _validate_year(year)
    month_key = _month_key(month, year)

    connection = _get_db_connection()
    try:
        rows = connection.execute(
            """
            SELECT
                c.id AS category_id,
                c.name AS category,
                b.id AS budget_id,
                b.amount_limit_paisa AS amount_limit_paisa,
                COALESCE(SUM(t.amount_paisa), 0) AS spent_paisa
            FROM categories c
            LEFT JOIN budgets b
                ON b.category_id = c.id
               AND b.month = ?
               AND b.year = ?
            LEFT JOIN transactions t
                ON t.category_id = c.id
               AND t.type = 'expense'
               AND substr(t.transaction_date, 1, 7) = ?
            WHERE c.type = 'expense'
            GROUP BY c.id, c.name, b.id, b.amount_limit_paisa
            HAVING b.id IS NOT NULL
                OR COALESCE(SUM(t.amount_paisa), 0) > 0
            ORDER BY c.name, c.id
            """,
            (month, year, month_key)
        ).fetchall()
    finally:
        connection.close()

    summary = []

    for row in rows:
        amount_limit_paisa = row["amount_limit_paisa"]
        spent_paisa = row["spent_paisa"]
        remaining_paisa = None
        is_over_budget = False
        alert_message = None

        if amount_limit_paisa is not None:
            remaining_paisa = amount_limit_paisa - spent_paisa
            is_over_budget = spent_paisa > amount_limit_paisa

            if is_over_budget:
                over_by_paisa = spent_paisa - amount_limit_paisa
                alert_message = (
                    f"{row['category']} budget exceeded by "
                    f"{_format_paisa(over_by_paisa)} "
                    f"(limit {_format_paisa(amount_limit_paisa)}, "
                    f"spent {_format_paisa(spent_paisa)})."
                )

        summary.append({
            "budget_id": row["budget_id"],
            "category_id": row["category_id"],
            "category": row["category"],
            "month": month,
            "year": year,
            "amount_limit_paisa": amount_limit_paisa,
            "spent_paisa": spent_paisa,
            "remaining_paisa": remaining_paisa,
            "is_over_budget": is_over_budget,
            "alert_message": alert_message
        })

    return summary


def get_overspending_alerts(month, year):
    """Return alert details for budgets exceeded in the given month."""
    alerts = []

    for item in get_spending_summary(month, year):
        if not item["is_over_budget"]:
            continue

        alerts.append({
            "budget_id": item["budget_id"],
            "category_id": item["category_id"],
            "category": item["category"],
            "month": item["month"],
            "year": item["year"],
            "amount_limit_paisa": item["amount_limit_paisa"],
            "spent_paisa": item["spent_paisa"],
            "over_by_paisa": item["spent_paisa"] - item["amount_limit_paisa"],
            "message": item["alert_message"]
        })

    return alerts
