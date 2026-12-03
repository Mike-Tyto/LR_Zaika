from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from core.events import OperationRejected
from core.module import ModuleContext
from core.protocols import AccountsAPI, AuthAPI
from core.schemas import (
    TransferCompletedPayload,
    TransferRejectedPayload,
    TransferRequestedPayload,
)

logger = logging.getLogger(__name__)


class TransfersModule:
    name = "transfers"

    def initialize(self, ctx: ModuleContext) -> None:
        accounts = ctx.registry.get(AccountsAPI)
        auth = ctx.registry.get(AuthAPI)

        def cmd_transfer(args: list[str]) -> None:
            if len(args) < 3:
                raise ValueError("usage: transfer <from> <to> <amount>")
            user = auth.current_user()
            if not user:
                raise OperationRejected("Сначала войдите")
            from_acc, to_acc, amount = args[0], args[1], float(args[2])
            if from_acc == to_acc:
                raise OperationRejected("Счета совпадают")

            req = TransferRequestedPayload(
                from_account=from_acc, to_account=to_acc, amount=amount, currency="RUB"
            ).model_dump()
            try:
                ctx.bus.publish("transfer.requested", req)
            except OperationRejected as exc:
                ctx.bus.publish(
                    "transfer.rejected",
                    TransferRejectedPayload(
                        from_account=from_acc, to_account=to_acc,
                        amount=amount, reason=exc.reason,
                    ).model_dump(),
                )
                raise

            fee = 0.0
            op_id = str(uuid.uuid4())
            fee_payload = {"amount": amount, "currency": "RUB"}
            ctx.bus.publish("fee.calculate", fee_payload)
            fee = float(fee_payload.get("fee", 0.0))

            total = amount + fee
            if accounts.get_balance(from_acc) < total:
                raise OperationRejected("Недостаточно средств (с учётом комиссии)")

            accounts.debit(from_acc, total)
            accounts.credit(to_acc, amount)

            payload = TransferCompletedPayload(
                operation_id=op_id,
                from_account=from_acc,
                to_account=to_acc,
                amount=amount,
                fee=fee,
                ts=datetime.now(timezone.utc),
            ).model_dump()
            ctx.bus.publish("transfer.completed", payload)
            if fee > 0:
                ctx.bus.publish(
                    "fee.charged",
                    {"operation_id": op_id, "account_id": from_acc, "fee": fee},
                )
            print(f"OK: переведено {amount:.2f} (комиссия {fee:.2f})")

        ctx.cli.register("transfer", cmd_transfer, "transfer <from> <to> <amount>")


def module() -> TransfersModule:
    return TransfersModule()