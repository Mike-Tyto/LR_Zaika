"""Пользовательские исключения банковской системы."""


class BankError(Exception):
    """Базовое исключение банковской системы."""


class InsufficientFundsError(BankError):
    """Недостаточно средств или превышен кредитный лимит."""


class InvalidAmountError(BankError):
    """Передана недопустимая денежная сумма."""


class AccountFrozenError(BankError):
    """Операция запрещена: счёт заблокирован."""


class AccountNotFoundError(BankError):
    """Счёт не найден."""


class DailyLimitExceededError(BankError):
    """Превышен дневной лимит переводов."""


class WithdrawalLimitError(BankError):
    """Превышено допустимое число снятий."""


class CurrencyServiceError(BankError):
    """Ошибка внешнего сервиса курсов валют."""
