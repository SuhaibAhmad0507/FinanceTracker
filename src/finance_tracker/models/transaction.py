
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal


TransactionType = Literal["income", "expense"]


@dataclass
class Transaction:
    """
    Represents a single income or expense transaction.
    """

    id: int | None
    transaction_type: TransactionType
    amount: Decimal
    category_id: int
    description: str
    transaction_date: date
