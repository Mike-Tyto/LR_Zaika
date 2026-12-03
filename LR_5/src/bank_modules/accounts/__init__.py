from __future__ import annotations

import logging
import uuid

from core.events import OperationRejected
from core.module import ModuleContext
from core.protocols import AccountsAPI, AuthAPI, Repository
from core.schemas import AccountClosedPayload, AccountOpenedPayload

logger = logging.getLogger(__name__)


class AccountsService(AccountsAPI):
    def __init__(self, repo: Repository, auth: AuthAPI) -> None:
        self.repo = repo
        self.auth = auth

    def _require(self, account_id: str) -> dict:
        acc = self.repo.get("accounts", account_id)
        if not acc:
            raise OperationRejected(f"Счёт {account_id} не найден")
        if acc["status"] != "active":
            raise OperationRejected(f"Счёт {account_id} закрыт")
        return acc

    def open_account(self, owner_id: str, acc_type: str = "current", currency: str = "RUB") -> dict:
        if acc_type not in {"current", "savings"}:
            raise OperationRejected("type ∈ {current, savings}")
        acc = {
            "account_id": str(uuid.uuid4())[:8],
            "owner_id": owner_id,
            "type": acc_type,
            "currency": currency.upper(),
            "balance": 0.0,
            "status": "active",
        }
        self.repo.put("accounts", acc["account_id"], acc)
        return acc

    def close_account(self, account_id: str) -> None:
        acc = self._require(account_id)
        if acc["balance"] != 0:
            raise OperationRejected("Нельзя закрыть счёт с ненулевым балансом")
        acc["status"] = "closed"
        self.repo.put("accounts", account_id, acc)

    def get_balance(self, account_id: str) -> float:
        return self._require(account_id)["balance"]

    def debit(self, account_id: str, amount: float) -> float:
        acc = self._require(account_id)
        if acc["balance"] < amount:
            raise OperationRejected("Недостаточно средств")
        acc["balance"] -= amount
        self.repo.put("accounts", account_id, acc)
        return acc["balance"]

    def credit(self, account_id: str, amount: float) -> float:
        acc = self._require(account_id)
        acc["balance"] += amount
        self.repo.put("accounts", account_id, acc)
        return acc["balance"]

    def account_exists(self, account_id: str) -> bool:
        return self.repo.get("accounts", account_id) is not None

    def get_owner(self, account_id: str) -> str | None:
        acc = self.repo.get("accounts", account_id)
        return acc["owner_id"] if acc else None

    def list_accounts(self, owner_id: str) -> list[dict]:
        return [a for a in self.repo.all("accounts") if a["owner_id"] == owner_id]


class AccountsModule:
    name = "accounts"

    def initialize(self, ctx: ModuleContext) -> None:
        repo = ctx.registry.get(Repository)
        auth = ctx.registry.get(AuthAPI)
        service = AccountsService(repo, auth)
        ctx.registry.register(AccountsAPI, service)

        def cmd_open(args: list[str]) -> None:
            user = auth.current_user()
            if not user:
                raise OperationRejected("Сначала войдите")
            acc_type = args[0] if args else "current"
            currency = args[1] if len(args) > 1 else "RUB"
            acc = service.open_account(user["user_id"], acc_type, currency)
            payload = AccountOpenedPayload(
                account_id=acc["account_id"],
                owner_id=acc["owner_id"],
                type=acc["type"],
                currency=acc["currency"],
            ).model_dump()
            ctx.bus.publish("account.opened", payload)
            print(f"OK: счёт {acc['account_id']} ({acc['type']}, {acc['currency']})")

        def cmd_close(args: list[str]) -> None:
            if not args:
                raise ValueError("usage: close <account_id>")
            service.close_account(args[0])
            ctx.bus.publish("account.closed", AccountClosedPayload(account_id=args[0]).model_dump())
            print(f"OK: счёт {args[0]} закрыт")

        def cmd_accounts(_args: list[str]) -> None:
            user = auth.current_user()
            if not user:
                raise OperationRejected("Сначала войдите")
            for a in service.list_accounts(user["user_id"]):
                print(f"  {a['account_id']:10s} {a['type']:8s} {a['currency']:4s} "
                      f"balance={a['balance']:.2f} [{a['status']}]")

        def cmd_balance(args: list[str]) -> None:
            if not args:
                raise ValueError("usage: balance <account_id>")
            print(f"{args[0]}: {service.get_balance(args[0]):.2f}")

        ctx.cli.register("open", cmd_open, "open [current|savings] [RUB]")
        ctx.cli.register("close", cmd_close, "close <account_id>")
        ctx.cli.register("accounts", cmd_accounts, "accounts — мои счета")
        ctx.cli.register("balance", cmd_balance, "balance <account_id>")


def module() -> AccountsModule:
    return AccountsModule()