from datetime import datetime, timezone
from decimal import Decimal

import pytest

from bank.exceptions import (
    AccountFrozenError, InsufficientFundsError, InvalidAmountError,
    WithdrawalLimitError,
)
from bank.models.account import DebitAccount, SavingsAccount, CreditAccount


class FixedClock:
    def __init__(self, current):
        self.current = current

    def __call__(self):
        return self.current


def test_debit_deposit_withdraw_and_history():
    account = DebitAccount("a-1", "c-1")
    account.deposit(Decimal("100.00"))
    account.withdraw(Decimal("35.50"))
    assert account.balance == Decimal("64.50")
    assert [item.transaction_type for item in account.get_history()] == ["deposit", "withdraw"]


@pytest.mark.parametrize("amount", [Decimal("0"), Decimal("-1"), 1.25])
def test_deposit_rejects_invalid_amount(amount):
    account = DebitAccount("a-1", "c-1")
    with pytest.raises(InvalidAmountError, match="Сумма"):
        account.deposit(amount)


@pytest.mark.parametrize(
    "balance, withdrawal, succeeds",
    [(Decimal("100"), Decimal("100"), True),
     (Decimal("100"), Decimal("100.01"), False)],
)
def test_debit_balance_boundary(balance, withdrawal, succeeds):
    account = DebitAccount("a-1", "c-1")
    account.deposit(balance)
    if succeeds:
        account.withdraw(withdrawal)
        assert account.balance == Decimal("0")
    else:
        with pytest.raises(InsufficientFundsError, match="Недостаточно средств"):
            account.withdraw(withdrawal)


def test_frozen_account_rejects_operations():
    account = DebitAccount("a-1", "c-1")
    account.is_frozen = True
    with pytest.raises(AccountFrozenError, match="заблокирован"):
        account.deposit(Decimal("10"))


def test_savings_account_allows_only_three_withdrawals_per_month():
    clock = FixedClock(datetime(2026, 5, 10, tzinfo=timezone.utc))
    account = SavingsAccount("s-1", "c-1", clock=clock)
    account.deposit(Decimal("100"))
    for _ in range(3):
        account.withdraw(Decimal("1"))
    with pytest.raises(WithdrawalLimitError, match="3 в месяц"):
        account.withdraw(Decimal("1"))


def test_savings_withdrawal_counter_resets_next_month():
    clock = FixedClock(datetime(2026, 5, 10, tzinfo=timezone.utc))
    account = SavingsAccount("s-1", "c-1", clock=clock)
    account.deposit(Decimal("100"))
    for _ in range(3):
        account.withdraw(Decimal("1"))
    clock.current = datetime(2026, 6, 1, tzinfo=timezone.utc)
    account.withdraw(Decimal("1"))
    assert account.balance == Decimal("96")


def test_credit_account_allows_exact_credit_limit_but_not_more():
    account = CreditAccount("cr-1", "c-1", credit_limit=Decimal("500"))
    account.withdraw(Decimal("500"))
    assert account.balance == Decimal("-500")
    with pytest.raises(InsufficientFundsError, match="кредитный лимит"):
        account.withdraw(Decimal("0.01"))
