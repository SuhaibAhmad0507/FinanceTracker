
from datetime import date
from decimal import Decimal, InvalidOperation

from ..database.connection import DATABASE_PATH, get_connection
from ..database.repositories import TransactionRepository
from ..models.transaction import Transaction


class TransactionService:
    """Validates and manages financial transactions."""

    def __init__(self, db_path=DATABASE_PATH):
        self.repository = TransactionRepository(db_path)
        self.db_path = db_path

    def validate_transaction(self, transaction: Transaction) -> None:
        """Validate transaction information."""

        if transaction.transaction_type not in ("income", "expense"):
            raise ValueError("Transaction type must be income or expense.")

        try:
            amount = Decimal(str(transaction.amount))
        except (InvalidOperation, ValueError, TypeError):
            raise ValueError("Amount must be a valid number.")

        if not amount.is_finite() or amount <= 0:
            raise ValueError("Amount must be a finite positive number.")

        if not isinstance(transaction.category_id, int) or isinstance(
            transaction.category_id, bool
        ) or transaction.category_id <= 0:
            raise ValueError("A valid category ID is required.")

        if not isinstance(transaction.description, str):
            raise ValueError("Description must be text.")

        if not transaction.description.strip():
            raise ValueError("Description cannot be empty.")

        if not isinstance(transaction.transaction_date, date):
            raise ValueError("A valid transaction date is required.")

        connection = get_connection(self.db_path)

        try:
            category = connection.execute(
                """
                SELECT id
                FROM categories
                WHERE id = ? AND type = ?
                """,
                (
                    transaction.category_id,
                    transaction.transaction_type,
                ),
            ).fetchone()

            if category is None:
                raise ValueError(
                    "Category does not exist or does not match transaction type."
                )

        finally:
            connection.close()

    def add_transaction(self, transaction: Transaction) -> int:
        self.validate_transaction(transaction)
        return self.repository.add_transaction(transaction)

    def update_transaction(self, transaction: Transaction) -> bool:
        self.validate_transaction(transaction)

        if transaction.id is None:
            raise ValueError("Transaction ID is required.")

        if self.repository.get_transaction(transaction.id) is None:
            return False

        return self.repository.update_transaction(transaction)

    def delete_transaction(self, transaction_id: int) -> bool:
        return self.repository.delete_transaction(transaction_id)

    def get_transaction(self, transaction_id: int):
        return self.repository.get_transaction(transaction_id)

    def list_transactions(self, **filters):
        return self.repository.list_transactions(**filters)
