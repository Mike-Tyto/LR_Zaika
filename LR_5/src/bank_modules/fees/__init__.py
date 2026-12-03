from __future__ import annotations

import logging

from core.module import ModuleContext
from core.schemas import TransferRequestedPayload

logger = logging.getLogger(__name__)


class FeesModule:
    name = "fees"

    def initialize(self, ctx: ModuleContext) -> None:
        cfg = ctx.for_module("fees")
        percent = float(cfg.get("transfer_percent", 0.5))
        min_fee = float(cfg.get("min_fee", 1.0))

        def on_fee_calc(p: dict) -> None:
            p["fee"] = max(min_fee, p["amount"] * percent / 100.0)

        def on_transfer_requested(p: dict) -> None:
            TransferRequestedPayload(**p)

        ctx.bus.subscribe("fee.calculate", on_fee_calc)
        ctx.bus.subscribe("transfer.requested", on_transfer_requested)
        logger.info("fees: percent=%.2f%%, min=%.2f", percent, min_fee)


def module() -> FeesModule:
    return FeesModule()