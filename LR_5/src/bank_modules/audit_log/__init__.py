from __future__ import annotations

import logging

from core.module import ModuleContext

logger = logging.getLogger(__name__)


class AuditLogModule:
    name = "audit_log"

    def initialize(self, ctx: ModuleContext) -> None:
        events_of_interest = {
            "user.registered", "user.logged_in",
            "account.opened", "account.closed",
            "money.deposited", "money.withdrawn",
            "transfer.completed", "transfer.rejected",
            "fraud.detected", "operation.reversed",
        }

        for event in events_of_interest:
            def make_handler(ev: str):
                def handler(p: dict) -> None:
                    logger.info("AUDIT %s: %s", ev, p)
                return handler
            ctx.bus.subscribe(event, make_handler(event))


def module() -> AuditLogModule:
    return AuditLogModule()