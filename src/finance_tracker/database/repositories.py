
from datetime import date
from decimal import Decimal

from .connection import DATABASE_PATH, get_connection
from ..models.transaction import Transaction


class TransactionRepository:
    """Handles database operations for financial transactions."""

    def __init__(self, db_path=DATABASE_PATH):
        self.db_path = db_path

    def add_transaction(self, transaction: Transaction) -> int:
        """Insert a transaction and return its database ID."""

        connection = get_connection(self.db_path)

        try:
            cursor = connection.execute(
                """
                INSERT INTO transactions
                (type, amount, category_id, description, transaction_date)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    transaction.transaction_type,
                    str(transaction.amount),
                    transaction.category_id,
                    transaction.description,
                    transaction.transaction_date.isoformat(),
                ),
            )

            connection.commit()
            return cursor.lastrowid

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    def get_transaction(self, transaction_id: int) -> Transaction | None:
        """Retrieve one transaction using its ID."""

        connection = get_connection(self.db_path)

        try:
            row = connection.execute(
                """
                SELECT id, type, amount, category_id,
                       description, transaction_date
                FROM transactions
                WHERE id = ?
                """,
                (transaction_id,),
            ).fetchone()

            if row is None:
                return None

            return Transaction(
                id=row["id"],
                transaction_type=row["type"],
                amount=Decimal(row["amount"]),
                category_id=row["category_id"],
                description=row["description"],
                transaction_date=date.fromisoformat(
                    row["transaction_date"]
                ),
            )

        finally:
            connection.close()


    def update_transaction(self, transaction: Transaction) -> bool:
        """Update an existing transaction."""

        if transaction.id is None:
            raise ValueError("Transaction ID is required for updating.")

        connection = get_connection(self.db_path)

        try:
            cursor = connection.execute(
                """
                UPDATE transactions
                SET type = ?,
                    amount = ?,
                    category_id = ?,
                    description = ?,
                    transaction_date = ?
                WHERE id = ?
                """,
                (
                    transaction.transaction_type,
                    str(transaction.amount),
                    transaction.category_id,
                    transaction.description,
                    transaction.transaction_date.isoformat(),
                    transaction.id,
                ),
            )

            connection.commit()
            return cursor.rowcount > 0

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    def delete_transaction(self, transaction_id: int) -> bool:
        """Delete a transaction using its ID."""

        connection = get_connection(self.db_path)

        try:
            cursor = connection.execute(
                "DELETE FROM transactions WHERE id = ?",
                (transaction_id,),
            )

            connection.commit()
            return cursor.rowcount > 0

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    def list_transactions(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
        transaction_type: str | None = None,
        category_id: int | None = None,
        search_text: str | None = None,
    ) -> list[Transaction]:
        """Retrieve transactions with optional filters."""

        query = """
            SELECT id, type, amount, category_id,
                   description, transaction_date
            FROM transactions
            WHERE 1 = 1
        """

        parameters = []

        if start_date is not None:
            query += " AND transaction_date >= ?"
            parameters.append(start_date.isoformat())

        if end_date is not None:
            query += " AND transaction_date <= ?"
            parameters.append(end_date.isoformat())

        if transaction_type is not None:
            query += " AND type = ?"
            parameters.append(transaction_type)

        if category_id is not None:
            query += " AND category_id = ?"
            parameters.append(category_id)

        if search_text:
            query += " AND description LIKE ?"
            parameters.append(f"%{search_text}%")

        query += " ORDER BY transaction_date DESC, id DESC"

        connection = get_connection(self.db_path)

        try:
            rows = connection.execute(query, parameters).fetchall()

            return [
                Transaction(
                    id=row["id"],
                    transaction_type=row["type"],
                    amount=Decimal(row["amount"]),
                    category_id=row["category_id"],
                    description=row["description"],
                    transaction_date=date.fromisoformat(
                        row["transaction_date"]
                    ),
                )
                for row in rows
            ]

        finally:
            connection.close()
