"""Модель банковской операции."""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal


@dataclass(frozen=True)
class Transaction:
    timestamp: datetime
    transaction_type: str
    amount: Decimal
    status: str = "completed"

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal):
            raise TypeError("Сумма транзакции должна иметь тип Decimal")
        if self.amount <= Decimal("0"):
            raise ValueError("Сумма транзакции должна быть положительной")

    @classmethod
    def create(cls, transaction_type: str, amount: Decimal, timestamp=None):
        return cls(
            timestamp=timestamp or datetime.now(timezone.utc),
            transaction_type=transaction_type,
            amount=amount,
        )
