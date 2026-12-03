from __future__ import annotations

import logging
from collections import defaultdict, deque
from datetime import datetime, timezone

from core.events import OperationRejected
from core.module import ModuleContext

logger = logging.getLogger(__name__)


class FraudControlModule:
    name = "fraud_control"

    def initialize(self, ctx: ModuleContext) -> None:
        cfg = ctx.for_module("fraud_control")
        max_single = float(cfg.get("max_single_operation", 50000))
        max_per_min = int(cfg.get("max_operations_per_minute", 5))
        recent: dict[str, deque] = defaultdict(lambda: deque(maxlen=max_per_min + 1))

        def track(key: str) -> None:
            now = datetime.now(timezone.utc).timestamp()
            recent[key].append(now)
            fresh = [t for t in recent[key] if now - t < 60]
            if len(fresh) > max_per_min:
                raise OperationRejected("Слишком много операций за минуту")

        def guard(account_key: str, amount: float, operation: str) -> None:
            if amount > max_single:
                ctx.bus.publish("fraud.detected", {
                    "user_id": account_key, "operation": operation,
                    "reason": f"Сумма {amount} > порога {max_single}",
                })
                raise OperationRejected("Операция заблокирована фрод-контролем")
            track(account_key)

        def on_deposit(p: dict) -> None:
            guard(p["account_id"], p["amount"], "deposit")

        def on_withdrawal(p: dict) -> None:
            guard(p["account_id"], p["amount"], "withdrawal")

        def on_transfer(p: dict) -> None:
            guard(p["from_account"], p["amount"], "transfer")

        def on_login(p: dict) -> None:
            track(p["user_id"])

        ctx.bus.subscribe("deposit.requested", on_deposit)
        ctx.bus.subscribe("withdrawal.requested", on_withdrawal)
        ctx.bus.subscribe("transfer.requested", on_transfer)
        ctx.bus.subscribe("user.logged_in", on_login)
        logger.info("fraud_control: max_single=%.2f, max_per_min=%d", max_single, max_per_min)


def module() -> FraudControlModule:
    return FraudControlModule()