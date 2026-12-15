"""Модель клиента банка."""
from dataclasses import dataclass, field
import re


_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass
class Customer:
    customer_id: str
    full_name: str
    email: str
    accounts: list = field(default_factory=list)

    def __post_init__(self) -> None:
        if not isinstance(self.customer_id, str) or not self.customer_id.strip():
            raise ValueError("Идентификатор клиента не может быть пустым")
        if not isinstance(self.full_name, str) or not self.full_name.strip():
            raise ValueError("ФИО клиента не может быть пустым")
        if not isinstance(self.email, str) or not _EMAIL_RE.fullmatch(self.email):
            raise ValueError(f"Некорректный email: {self.email!r}")

    def add_account(self, account_id: str) -> None:
        if account_id not in self.accounts:
            self.accounts.append(account_id)
