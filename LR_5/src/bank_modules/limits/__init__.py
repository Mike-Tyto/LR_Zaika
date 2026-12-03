from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime, timezone

from core.events import OperationRejected
from core.module import ModuleContext
from core.protocols import OperationRecord

logger = logging.getLogger(__name__)


class LimitsModule:
    name = "limits"

    def initialize(self, ctx: ModuleContext) -> None:
        cfg = ctx.for_module("limits")
        daily = float(cfg.get("daily_limit", 100000))
        monthly = float(cfg.get("monthly_limit", 1000000))
        usage_daily: dict[str, float] = defaultdict(float)
        usage_month: dict[str, float] = defaultdict(float)

        def check(account_id: str, amount: float) -> None:
            if usage_daily[account_id] + amount > daily:
                raise OperationRejected(f"Превышен дневной лимит ({daily})")
            if usage_month[account_id] + amount > monthly:
                raise OperationRejected(f"Превышен месячный лимит ({monthly})")

        def on_deposit_req(p: dict) -> None:
            check(p["account_id"], p["amount"])

        def on_withdrawal_req(p: dict) -> None:
            check(p["account_id"], p["amount"])

        def on_transfer_req(p: dict) -> None:
            check(p["from_account"], p["amount"])

        def commit(kind: str):
            def handler(p: dict) -> None:
                account_id = p.get("account_id") or p.get("from_account")
                if account_id:
                    usage_daily[account_id] += p["amount"]
                    usage_month[account_id] += p["amount"]
            return handler

        ctx.bus.subscribe("deposit.requested", on_deposit_req)
        ctx.bus.subscribe("withdrawal.requested", on_withdrawal_req)
        ctx.bus.subscribe("transfer.requested", on_transfer_req)
        ctx.bus.subscribe("money.deposited", commit("deposit"))
        ctx.bus.subscribe("money.withdrawn", commit("withdrawal"))
        ctx.bus.subscribe("transfer.completed", commit("transfer"))
        logger.info("limits: daily=%.2f, monthly=%.2f", daily, monthly)


def module() -> LimitsModule:
    return LimitsModule()