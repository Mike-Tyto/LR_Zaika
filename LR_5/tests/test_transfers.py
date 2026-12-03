from core.events import EventBus, OperationRejected
from core.module import ModuleContext
from core.protocols import AccountsAPI, AuthAPI
from core.registry import Registry
from core.cli import CommandRegistry

from bank_modules.accounts import AccountsModule
from bank_modules.auth import AuthModule
from bank_modules.persistence import PersistenceModule
from bank_modules.reports import ReportsModule
from bank_modules.transfers import TransfersModule
from bank_modules.limits import LimitsModule
from bank_modules.fees import FeesModule
from bank_modules.fraud_control import FraudControlModule


def build():
    cfg = {
        "persistence": {"backend": "memory"},
        "limits": {"daily_limit": 1000, "monthly_limit": 5000},
        "fees": {"transfer_percent": 1.0, "min_fee": 1.0},
        "fraud_control": {"max_single_operation": 10_000, "max_operations_per_minute": 100},
    }
    ctx = ModuleContext(EventBus(), Registry(), CommandRegistry(), cfg)
    for m in (PersistenceModule(), AuthModule(), AccountsModule(),
              ReportsModule(), LimitsModule(), FeesModule(),
              FraudControlModule(), TransfersModule()):
        m.initialize(ctx)
    return ctx


def test_transfer_between_accounts_with_fee():
    ctx = build()
    auth: AuthAPI = ctx.registry.get(AuthAPI)
    accounts: AccountsAPI = ctx.registry.get(AccountsAPI)
    u = auth.register("ann")
    auth.login("ann")
    a1 = accounts.open_account(u["user_id"])
    a2 = accounts.open_account(u["user_id"])
    accounts.credit(a1["account_id"], 500)

    ctx.cli.dispatch(f"transfer {a1['account_id']} {a2['account_id']} 100")

    assert abs(accounts.get_balance(a2["account_id"]) - 100) < 1e-6
    assert abs(accounts.get_balance(a1["account_id"]) - 399) < 1e-6


def test_transfer_rejected_by_limit():
    ctx = build()
    auth: AuthAPI = ctx.registry.get(AuthAPI)
    accounts: AccountsAPI = ctx.registry.get(AccountsAPI)
    u = auth.register("zed")
    auth.login("zed")
    a1 = accounts.open_account(u["user_id"])
    a2 = accounts.open_account(u["user_id"])
    accounts.credit(a1["account_id"], 5000)

    from core.schemas import TransferRequestedPayload
    req = TransferRequestedPayload(
        from_account=a1["account_id"],
        to_account=a2["account_id"],
        amount=2000,
        currency="RUB",
    ).model_dump()

    import pytest
    from core.events import OperationRejected
    with pytest.raises(OperationRejected):
        ctx.bus.publish("transfer.requested", req)