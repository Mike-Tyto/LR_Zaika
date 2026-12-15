"""Базовый класс счёта и специализированные типы счетов."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Callable

from bank.exceptions import (
    AccountFrozenError,
    InsufficientFundsError,
    InvalidAmountError,
    WithdrawalLimitError,
)
from bank.models.transaction import Transaction


def _to_decimal(value) -> Decimal:
    """Безопасно преобразует входную сумму в Decimal (без float)."""
    if isinstance(value, bool) or isinstance(value, float):
        raise InvalidAmountError(f"Сумма в недопустимом формате: {value!r}")
    try:
        amount = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise InvalidAmountError(f"Недопустимая сумма: {value!r}") from None
    if not amount.is_finite() or amount <= Decimal("0"):
        raise InvalidAmountError(f"Сумма должна быть положительной: {value!r}")
    return amount


class Account:
    def __init__(
        self,
        account_id: str,
        owner_id: str,
        currency: str = "RUB",
        clock: Callable[[], datetime] | None = None,
    ):
        if not account_id or not owner_id:
            raise ValueError("Идентификаторы счёта и владельца обязательны")
        self.account_id = account_id
        self.owner_id = owner_id
        self.currency = currency.upper()
        self._balance = Decimal("0")
        self.is_frozen = False
        self._history: list[Transaction] = []
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    @property
    def balance(self) -> Decimal:
        return self._balance

    def _now(self) -> datetime:
        return self._clock()

    def _check_active(self) -> None:
        if self.is_frozen:
            raise AccountFrozenError(f"Счёт {self.account_id} заблокирован")

    def _record(self, transaction_type: str, amount: Decimal) -> None:
        self._history.append(Transaction.create(transaction_type, amount, self._now()))

    def deposit(self, amount: Decimal) -> None:
        self._check_active()
        value = _to_decimal(amount)
        self._balance += value
        self._record("deposit", value)

    def withdraw(self, amount: Decimal) -> None:
        raise NotImplementedError("Метод withdraw должен быть реализован в классе-наследнике")

    def get_history(self) -> list[Transaction]:
        return list(self._history)


class DebitAccount(Account):
    """Дебетовый счёт: баланс не может быть отрицательным."""
    def withdraw(self, amount: Decimal) -> None:
        self._check_active()
        value = _to_decimal(amount)
        if value > self._balance:
            raise InsufficientFundsError(
                f"Недостаточно средств на счёте {self.account_id}"
            )
        self._balance -= value
        self._record("withdraw", value)


class SavingsAccount(Account):
    """Накопительный счёт с процентной ставкой и лимитом снятий в месяц."""
    def __init__(self, *args, interest_rate: Decimal = Decimal("0.05"), **kwargs):
        super().__init__(*args, **kwargs)
        try:
            self.interest_rate = Decimal(str(interest_rate))
        except (InvalidOperation, ValueError):
            raise ValueError("Некорректная процентная ставка") from None
        if not self.interest_rate.is_finite() or self.interest_rate < 0:
            raise ValueError("Процентная ставка не может быть отрицательной")
        self._withdrawal_count = 0
        self._withdrawal_month = (self._now().year, self._now().month)

    def _reset_monthly_counter_if_needed(self) -> None:
        now = self._now()
        current_month = (now.year, now.month)
        if current_month != self._withdrawal_month:
            self._withdrawal_month = current_month
            self._withdrawal_count = 0

    def withdraw(self, amount: Decimal) -> None:
        self._check_active()
        value = _to_decimal(amount)
        self._reset_monthly_counter_if_needed()
        if self._withdrawal_count >= 3:
            raise WithdrawalLimitError(
                f"Превышен лимит снятий со счёта {self.account_id}: 3 в месяц"
            )
        if value > self._balance:
            raise InsufficientFundsError(
                f"Недостаточно средств на счёте {self.account_id}"
            )
        self._balance -= value
        self._withdrawal_count += 1
        self._record("withdraw", value)


class CreditAccount(Account):
    """Кредитный счёт с возможностью отрицательного баланса в пределах лимита."""
    def __init__(self, *args, credit_limit: Decimal, **kwargs):
        super().__init__(*args, **kwargs)
        try:
            self.credit_limit = Decimal(str(credit_limit))
        except (InvalidOperation, ValueError):
            raise ValueError("Некорректный кредитный лимит") from None
        if not self.credit_limit.is_finite() or self.credit_limit < 0:
            raise ValueError("Кредитный лимит не может быть отрицательным")

    def withdraw(self, amount: Decimal) -> None:
        self._check_active()
        value = _to_decimal(amount)
        if self._balance - value < -self.credit_limit:
            raise InsufficientFundsError(
                f"Превышен кредитный лимит счёта {self.account_id}"
            )
        self._balance -= value
        self._record("withdraw", value)
