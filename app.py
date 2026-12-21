
import sqlite3
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from datetime import date

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

import features


app = Flask(__name__)
app.config["SECRET_KEY"] = "finance-tracker-local-development-key"

DATABASE = Path(__file__).parent / "finance_tracker.db"


# ---------------- DATABASE ----------------

def get_db_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    connection = get_db_connection()

    try:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL CHECK (type IN ('income', 'expense')),
                UNIQUE(name, type)
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL CHECK (type IN ('income', 'expense')),
                amount_paisa INTEGER NOT NULL CHECK (amount_paisa > 0),
                category_id INTEGER NOT NULL,
                description TEXT DEFAULT '',
                transaction_date TEXT NOT NULL,
                FOREIGN KEY (category_id) REFERENCES categories(id)
            );
        """)

        default_categories = [
            ("Salary", "income"),
            ("Business", "income"),
            ("Freelance", "income"),
            ("Gift", "income"),
            ("Other", "income"),
            ("Food", "expense"),
            ("Groceries", "expense"),
            ("Transport", "expense"),
            ("Bills", "expense"),
            ("Education", "expense"),
            ("Healthcare", "expense"),
            ("Entertainment", "expense"),
            ("Shopping", "expense"),
            ("Other", "expense")
        ]

        connection.executemany(
            "INSERT OR IGNORE INTO categories (name, type) VALUES (?, ?)",
            default_categories
        )

        # Initialize Maaz's budget table using this connection.
        features.initialize_budget_table(connection)

        connection.commit()

    finally:
        connection.close()


# ---------------- TRANSACTIONS ----------------

def convert_to_paisa(amount):
    """Convert a PKR amount into integer paisa."""

    try:
        value = Decimal(str(amount))
    except (InvalidOperation, ValueError):
        raise ValueError("Enter a valid amount.")

    if not value.is_finite() or value <= 0:
        raise ValueError("Amount must be greater than zero.")

    if value.as_tuple().exponent < -2:
        raise ValueError("Amount cannot have more than two decimal places.")

    return int(
        (value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    )


def add_transaction(transaction_type, amount, category_id,
                    transaction_date=None, description=""):
    """Add an income or expense transaction."""

    if transaction_type not in ("income", "expense"):
        raise ValueError("Invalid transaction type.")

    amount_paisa = convert_to_paisa(amount)

    try:
        category_id = int(category_id)
    except (TypeError, ValueError):
        raise ValueError("Select a valid category.")

    if transaction_date is None:
        transaction_date = date.today().isoformat()

    try:
        date.fromisoformat(transaction_date)
    except (TypeError, ValueError):
        raise ValueError("Enter a valid transaction date.")

    description = str(description).strip()

    connection = get_db_connection()

    try:
        category = connection.execute(
            "SELECT id FROM categories WHERE id = ? AND type = ?",
            (category_id, transaction_type)
        ).fetchone()

        if category is None:
            raise ValueError("Category does not match transaction type.")

        connection.execute("""
            INSERT INTO transactions
            (type, amount_paisa, category_id, description, transaction_date)
            VALUES (?, ?, ?, ?, ?)
        """, (
            transaction_type,
            amount_paisa,
            category_id,
            description,
            transaction_date
        ))

        connection.commit()

    finally:
        connection.close()


def get_transactions(search=None):
    """Retrieve transaction history, optionally filtered by search."""

    connection = get_db_connection()

    try:
        query = """
            SELECT
                transactions.id,
                transactions.type,
                transactions.amount_paisa,
                categories.name AS category,
                transactions.description,
                transactions.transaction_date
            FROM transactions
            JOIN categories
                ON transactions.category_id = categories.id
        """

        parameters = ()

        if search:
            query += """
                WHERE categories.name LIKE ?
                   OR transactions.description LIKE ?
                   OR transactions.type LIKE ?
            """
            term = f"%{search.strip()}%"
            parameters = (term, term, term)

        query += """
            ORDER BY transactions.transaction_date DESC,
                     transactions.id DESC
        """

        return connection.execute(query, parameters).fetchall()

    finally:
        connection.close()


def get_categories(category_type=None):
    """Retrieve all categories or filter by income/expense."""

    connection = get_db_connection()

    try:
        if category_type:
            if category_type not in ("income", "expense"):
                raise ValueError("Invalid category type.")

            return connection.execute(
                """
                SELECT id, name, type
                FROM categories
                WHERE type = ?
                ORDER BY name
                """,
                (category_type,)
            ).fetchall()

        return connection.execute(
            """
            SELECT id, name, type
            FROM categories
            ORDER BY type, name
            """
        ).fetchall()

    finally:
        connection.close()


def calculate_balance():
    """Calculate current balance in paisa."""

    connection = get_db_connection()

    try:
        result = connection.execute("""
            SELECT COALESCE(
                SUM(
                    CASE
                        WHEN type = 'income' THEN amount_paisa
                        ELSE -amount_paisa
                    END
                ), 0
            ) AS balance
            FROM transactions
        """).fetchone()

        return result["balance"]

    finally:
        connection.close()


def calculate_totals():
    """Calculate total income and expenses in paisa."""

    connection = get_db_connection()

    try:
        result = connection.execute("""
            SELECT
                COALESCE(SUM(
                    CASE WHEN type = 'income'
                    THEN amount_paisa ELSE 0 END
                ), 0) AS total_income,

                COALESCE(SUM(
                    CASE WHEN type = 'expense'
                    THEN amount_paisa ELSE 0 END
                ), 0) AS total_expense

            FROM transactions
        """).fetchone()

        return result["total_income"], result["total_expense"]

    finally:
        connection.close()


# ---------------- FLASK ROUTES ----------------

@app.route("/")
def home():
    """Display the dashboard and transaction history."""

    today = date.today()
    search_query = request.args.get("search", "").strip()

    total_income, total_expense = calculate_totals()

    budgets = features.get_budgets(today.month, today.year)
    spending_summary = features.get_spending_summary(
        today.month, today.year
    )
    alerts = features.get_overspending_alerts(
        today.month, today.year
    )

    return render_template(
        "index.html",
        balance=calculate_balance(),
        total_income=total_income,
        total_expense=total_expense,
        transactions=get_transactions(search_query),
        categories=get_categories(),
        search_query=search_query,
        budgets=budgets,
        spending_summary=spending_summary,
        alerts=alerts
    )


@app.route("/add-transaction", methods=["POST"])
def add_transaction_route():
    """Handle transaction form submission."""

    try:
        add_transaction(
            transaction_type=request.form.get("type"),
            amount=request.form.get("amount"),
            category_id=request.form.get("category_id"),
            transaction_date=request.form.get("transaction_date"),
            description=request.form.get("description", "")
        )

        flash("Transaction added successfully!", "success")

    except ValueError as error:
        flash(str(error), "danger")

    return redirect(url_for("home"))


@app.route("/set-budget", methods=["POST"])
def set_budget():
    """Handle monthly budget form submission."""

    try:
        features.create_budget(
            category_id=request.form.get("category_id"),
            amount_limit=request.form.get("amount_limit"),
            month=request.form.get("month"),
            year=request.form.get("year")
        )

        flash("Monthly budget saved successfully!", "success")

    except ValueError as error:
        flash(str(error), "danger")

    return redirect(url_for("home"))


# ---------------- APPLICATION START ----------------

if __name__ == "__main__":
    initialize_database()
    app.run(debug=True)
