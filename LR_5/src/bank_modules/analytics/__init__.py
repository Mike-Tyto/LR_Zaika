from __future__ import annotations

import logging
from collections import Counter

from core.module import ModuleContext

logger = logging.getLogger(__name__)


class AnalyticsModule:
    name = "analytics"

    def initialize(self, ctx: ModuleContext) -> None:
        stats: Counter = Counter()

        def on_withdrawal(p: dict) -> None:
            stats["withdrawn_total"] += p["amount"]
            stats["withdrawals_count"] += 1

        def on_transfer(p: dict) -> None:
            stats["transferred_total"] += p["amount"]
            stats["transfers_count"] += 1

        def cmd_stats(_args: list[str]) -> None:
            for k, v in stats.items():
                print(f"  {k:22s} {v}")

        ctx.bus.subscribe("money.withdrawn", on_withdrawal)
        ctx.bus.subscribe("transfer.completed", on_transfer)
        ctx.cli.register("stats", cmd_stats, "stats — статистика операций")


def module() -> AnalyticsModule:
    return AnalyticsModule()