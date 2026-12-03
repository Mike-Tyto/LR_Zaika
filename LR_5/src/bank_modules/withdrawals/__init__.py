from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from core.events import OperationRejected
from core.module import ModuleContext
from core.protocols import AccountsAPI, AuthAPI
from core.schemas import MoneyMovementPayload, WithdrawalRequestedPayload

logger = logging.getLogger(__name__)


class WithdrawalsModule:
    name = "withdrawals"

    def initialize(self, ctx: ModuleContext) -> None:
        accounts = ctx.registry.get(AccountsAPI)
        auth = ctx.registry.get(AuthAPI)

        def cmd_withdraw(args: list[str]) -> None:
            if len(args) < 2:
                raise ValueError("usage: withdraw <account_id> <amount>")
            user = auth.current_user()
            if not user:
                raise OperationRejected("Сначала войдите")
            account_id, amount = args[0], float(args[1])

            req = WithdrawalRequestedPayload(account_id=account_id, amount=amount).model_dump()
            ctx.bus.publish("withdrawal.requested", req)

            new_balance = accounts.debit(account_id, amount)
            payload = MoneyMovementPayload(
                operation_id=str(uuid.uuid4()),
                account_id=account_id,
                amount=amount,
                ts=datetime.now(timezone.utc),
            ).model_dump()
            ctx.bus.publish("money.withdrawn", payload)
            print(f"OK: снято {amount:.2f}, баланс {new_balance:.2f}")

        ctx.cli.register("withdraw", cmd_withdraw, "withdraw <account_id> <amount>")


def module() -> WithdrawalsModule:
    return WithdrawalsModule()