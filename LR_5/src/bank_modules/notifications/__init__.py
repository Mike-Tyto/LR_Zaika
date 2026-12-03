from __future__ import annotations

import logging

from core.module import ModuleContext
from core.protocols import Notifier
from core.schemas import (
    AccountOpenedPayload,
    MoneyMovementPayload,
    TransferCompletedPayload,
    TransferRejectedPayload,
    UserRegisteredPayload,
)

logger = logging.getLogger(__name__)


class LogNotifier:
    """Заглушка-нотификатор: пишет в лог + хранит in-memory для истории."""

    def __init__(self) -> None:
        self.history: list[tuple[str, str]] = []

    def notify(self, user_id: str, message: str) -> None:
        self.history.append((user_id, message))
        logger.info("NOTIFY user=%s | %s", user_id, message)


class NotificationsModule:
    name = "notifications"

    def initialize(self, ctx: ModuleContext) -> None:
        notifier = LogNotifier()
        ctx.registry.register(Notifier, notifier)

        def on_user_registered(p: dict) -> None:
            data = UserRegisteredPayload(**p)
            notifier.notify(data.user_id, f"Добро пожаловать, {data.login}!")

        def on_account_opened(p: dict) -> None:
            data = AccountOpenedPayload(**p)
            notifier.notify(data.owner_id, f"Открыт счёт {data.account_id} ({data.type}, {data.currency})")

        def on_deposit(p: dict) -> None:
            data = MoneyMovementPayload(**p)
            notifier.notify(data.account_id, f"Пополнение {data.amount} на счёт {data.account_id}")

        def on_withdrawal(p: dict) -> None:
            data = MoneyMovementPayload(**p)
            notifier.notify(data.account_id, f"Снятие {data.amount} со счёта {data.account_id}")

        def on_transfer(p: dict) -> None:
            data = TransferCompletedPayload(**p)
            notifier.notify(
                data.from_account,
                f"Перевод {data.amount} на {data.to_account} (комиссия {data.fee})",
            )

        def on_rejected(p: dict) -> None:
            data = TransferRejectedPayload(**p)
            notifier.notify(data.from_account, f"Перевод отклонён: {data.reason}")

        ctx.bus.subscribe("user.registered", on_user_registered)
        ctx.bus.subscribe("account.opened", on_account_opened)
        ctx.bus.subscribe("money.deposited", on_deposit)
        ctx.bus.subscribe("money.withdrawn", on_withdrawal)
        ctx.bus.subscribe("transfer.completed", on_transfer)
        ctx.bus.subscribe("transfer.rejected", on_rejected)


def module() -> NotificationsModule:
    return NotificationsModule()