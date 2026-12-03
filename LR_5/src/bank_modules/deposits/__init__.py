from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from core.events import OperationRejected
from core.module import ModuleContext
from core.protocols import AccountsAPI, AuthAPI
from core.schemas import DepositRequestedPayload, MoneyMovementPayload

logger = logging.getLogger(__name__)


class DepositsModule:
    name = "deposits"

    def initialize(self, ctx: ModuleContext) -> None:
        accounts = ctx.registry.get(AccountsAPI)
        auth = ctx.registry.get(AuthAPI)

        def cmd_deposit(args: list[str]) -> None:
            if len(args) < 2:
                raise ValueError("usage: deposit <account_id> <amount>")
            user = auth.current_user()
            if not user:
                raise OperationRejected("Сначала войдите")
            account_id, amount_str = args[0], args[1]
            amount = float(amount_str)

            req = DepositRequestedPayload(
                account_id=account_id, amount=amount, currency="RUB"
            ).model_dump()
            ctx.bus.publish("deposit.requested", req)

            new_balance = accounts.credit(account_id, amount)
            payload = MoneyMovementPayload(
                operation_id=str(uuid.uuid4()),
                account_id=account_id,
                amount=amount,
                currency="RUB",
                ts=datetime.now(timezone.utc),
            ).model_dump()
            ctx.bus.publish("money.deposited", payload)
            print(f"OK: пополнено {amount:.2f}, баланс {new_balance:.2f}")

        ctx.cli.register("deposit", cmd_deposit, "deposit <account_id> <amount>")


def module() -> DepositsModule:
    return DepositsModule()