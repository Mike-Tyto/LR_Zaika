from __future__ import annotations

import csv
import json
import logging
from pathlib import Path

from core.module import ModuleContext
from core.protocols import OperationRecord, Repository

logger = logging.getLogger(__name__)


class InMemoryOperationRecord(OperationRecord):
    def __init__(self, repo: Repository) -> None:
        self.repo = repo

    def add(self, operation: dict) -> None:
        self.repo.put("operations", operation["operation_id"], operation)

    def list_for_account(self, account_id: str) -> list[dict]:
        return [
            op for op in self.repo.all("operations")
            if op.get("account_id") == account_id
            or op.get("from_account") == account_id
            or op.get("to_account") == account_id
        ]


class ReportsModule:
    name = "reports"

    def initialize(self, ctx: ModuleContext) -> None:
        repo = ctx.registry.get(Repository)
        record = InMemoryOperationRecord(repo)
        ctx.registry.register(OperationRecord, record)

        def on_money_moved(kind: str):
            def handler(p: dict) -> None:
                record.add({"operation_id": p["operation_id"], "type": kind,
                            "account_id": p["account_id"], "amount": p["amount"],
                            "ts": str(p["ts"])})
            return handler

        def on_transfer_completed(p: dict) -> None:
            record.add({
                "operation_id": p["operation_id"], "type": "transfer",
                "from_account": p["from_account"], "to_account": p["to_account"],
                "amount": p["amount"], "fee": p["fee"], "ts": str(p["ts"]),
            })

        ctx.bus.subscribe("money.deposited", on_money_moved("deposit"))
        ctx.bus.subscribe("money.withdrawn", on_money_moved("withdrawal"))
        ctx.bus.subscribe("transfer.completed", on_transfer_completed)

        def cmd_statement(args: list[str]) -> None:
            if not args:
                raise ValueError("usage: statement <account_id> [csv|json]")
            account_id = args[0]
            fmt = args[1] if len(args) > 1 else "text"
            ops = record.list_for_account(account_id)
            if fmt == "csv":
                path = Path(f"statement_{account_id}.csv")
                with path.open("w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=sorted({k for op in ops for k in op}))
                    writer.writeheader()
                    writer.writerows(ops)
                print(f"OK: сохранено в {path}")
            elif fmt == "json":
                path = Path(f"statement_{account_id}.json")
                path.write_text(json.dumps(ops, ensure_ascii=False, indent=2), encoding="utf-8")
                print(f"OK: сохранено в {path}")
            else:
                for op in ops:
                    print(f"  {op['ts']} {op['type']:10s} {op.get('amount')}")

        ctx.cli.register("statement", cmd_statement, "statement <account_id> [csv|json]")


def module() -> ReportsModule:
    return ReportsModule()