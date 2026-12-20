
from datetime import date
from decimal import Decimal

from ..database.connection import DATABASE_PATH, get_connection
from ..database.repositories import TransactionRepository


class ReportService:
    """Calculates financial summaries and reports."""

    def __init__(self, db_path=DATABASE_PATH):
        self.repository = TransactionRepository(db_path)
        self.db_path = db_path

    def get_income_expense_summary(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        """Calculate income, expenses and net balance for a period."""

        transactions = self.repository.list_transactions(
            start_date=start_date,
            end_date=end_date,
        )

        total_income = Decimal("0")
        total_expenses = Decimal("0")

        for transaction in transactions:
            if transaction.transaction_type == "income":
                total_income += transaction.amount
            else:
                total_expenses += transaction.amount

        return {
            "total_income": total_income,
            "total_expenses": total_expenses,
            "balance": total_income - total_expenses,
        }

    def get_balance(self) -> Decimal:
        """Calculate the overall account balance."""

        summary = self.get_income_expense_summary()
        return summary["balance"]

    def get_category_expenses(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict]:
        """Calculate expenses grouped by category."""

        transactions = self.repository.list_transactions(
            start_date=start_date,
            end_date=end_date,
            transaction_type="expense",
        )

        totals = {}

        for transaction in transactions:
            category_id = transaction.category_id

            if category_id not in totals:
                totals[category_id] = Decimal("0")

            totals[category_id] += transaction.amount

        connection = get_connection(self.db_path)

        try:
            results = []

            for category_id, amount in totals.items():
                category = connection.execute(
                    "SELECT name FROM categories WHERE id = ?",
                    (category_id,),
                ).fetchone()

                if category is not None:
                    results.append({
                        "category_id": category_id,
                        "category_name": category["name"],
                        "total_expenses": amount,
                    })

            return sorted(
                results,
                key=lambda item: item["total_expenses"],
                reverse=True,
            )

        finally:
            connection.close()
