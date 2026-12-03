from __future__ import annotations

import logging
from collections import defaultdict

from core.module import ModuleContext

logger = logging.getLogger(__name__)


class BonusPointsModule:
    name = "bonus_points"

    def initialize(self, ctx: ModuleContext) -> None:
        cfg = ctx.for_module("bonus_points")
        deposit_rate = float(cfg.get("deposit_rate", 0.01))
        transfer_rate = float(cfg.get("transfer_rate", 0.005))
        points: dict[str, float] = defaultdict(float)

        def on_deposit(p: dict) -> None:
            earned = p["amount"] * deposit_rate
            points[p["account_id"]] += earned
            logger.info("bonus %s += %.2f", p["account_id"], earned)

        def on_transfer(p: dict) -> None:
            earned = p["amount"] * transfer_rate
            points[p["from_account"]] += earned
            logger.info("bonus %s += %.2f (transfer)", p["from_account"], earned)

        def cmd_points(args: list[str]) -> None:
            if not args:
                raise ValueError("usage: points <account_id>")
            print(f"Бонусы {args[0]}: {points[args[0]]:.2f}")

        ctx.bus.subscribe("money.deposited", on_deposit)
        ctx.bus.subscribe("transfer.completed", on_transfer)
        ctx.cli.register("points", cmd_points, "points <account_id> — бонусы")


def module() -> BonusPointsModule:
    return BonusPointsModule()