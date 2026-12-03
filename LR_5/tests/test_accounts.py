from core.events import EventBus, OperationRejected
from core.module import ModuleContext
from core.protocols import AccountsAPI, AuthAPI, Repository
from core.registry import Registry
from core.cli import CommandRegistry

from bank_modules.accounts import AccountsModule
from bank_modules.auth import AuthModule
from bank_modules.persistence import PersistenceModule


def build_ctx():
    cfg = {
        "persistence": {"backend": "memory"},
        "fees": {}, "limits": {}, "fraud_control": {},
        "bonus_points": {}, "logging": {},
    }
    ctx = ModuleContext(EventBus(), Registry(), CommandRegistry(), cfg)
    PersistenceModule().initialize(ctx)
    AuthModule().initialize(ctx)
    AccountsModule().initialize(ctx)
    return ctx


def test_open_and_balance():
    ctx = build_ctx()
    auth: AuthAPI = ctx.registry.get(AuthAPI)
    acc_api: AccountsAPI = ctx.registry.get(AccountsAPI)
    user = auth.register("alice")
    auth.login("alice")
    acc = ctx.registry.get(AccountsAPI).open_account(user["user_id"])
    assert acc_api.get_balance(acc["account_id"]) == 0
    acc_api.credit(acc["account_id"], 100)
    assert acc_api.get_balance(acc["account_id"]) == 100


def test_debit_more_than_balance():
    ctx = build_ctx()
    auth: AuthAPI = ctx.registry.get(AuthAPI)
    accounts: AccountsAPI = ctx.registry.get(AccountsAPI)
    u = auth.register("bob")
    auth.login("bob")
    a = accounts.open_account(u["user_id"])
    try:
        accounts.debit(a["account_id"], 50)
        assert False, "Ожидался OperationRejected"
    except OperationRejected:
        pass