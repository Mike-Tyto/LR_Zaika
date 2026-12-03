from __future__ import annotations

import logging
import sys
import tomllib
from pathlib import Path

from core.cli import CommandRegistry
from core.events import EventBus
from core.loader import init_modules, load_modules
from core.module import ModuleContext
from core.registry import Registry

from bank_modules import (
    accounts as m_accounts,
    analytics as m_analytics,
    audit_log as m_audit,
    auth as m_auth,
    bonus_points as m_bonus,
    deposits as m_deposits,
    fees as m_fees,
    fraud_control as m_fraud,
    limits as m_limits,
    notifications as m_notifications,
    persistence as m_persistence,
    reports as m_reports,
    transfers as m_transfers,
    withdrawals as m_withdrawals,
)

FALLBACK_MODULES = {
    "persistence": m_persistence.module,
    "notifications": m_notifications.module,
    "auth": m_auth.module,
    "accounts": m_accounts.module,
    "deposits": m_deposits.module,
    "withdrawals": m_withdrawals.module,
    "transfers": m_transfers.module,
    "reports": m_reports.module,
    "fees": m_fees.module,
    "limits": m_limits.module,
    "fraud_control": m_fraud.module,
    "bonus_points": m_bonus.module,
    "audit_log": m_audit.module,
    "analytics": m_analytics.module,
}


def _setup_logging(cfg: dict) -> None:
    log_cfg = cfg.get("logging", {})
    logging.basicConfig(
        level=getattr(logging, log_cfg.get("level", "INFO").upper(), logging.INFO),
        format=log_cfg.get("format", "%(asctime)s %(levelname)s %(name)s %(message)s"),
        handlers=[
            logging.FileHandler(log_cfg.get("file", "bank.log"), encoding="utf-8"),
            logging.StreamHandler(sys.stderr),
        ],
    )


def main() -> None:
    cfg_path = Path("config.toml")
    config = tomllib.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else {}
    _setup_logging(config)

    order = config.get("modules", {}).get("order") or list(FALLBACK_MODULES.keys())
    fallback_instances = {name: factory() for name, factory in FALLBACK_MODULES.items()}
    modules = load_modules(order, fallback_instances)

    bus = EventBus()
    registry = Registry()
    cli = CommandRegistry()
    ctx = ModuleContext(bus, registry, cli, config)
    init_modules(modules, ctx)

    print("Банковская система. help — команды, exit — выход.")
    while True:
        try:
            line = input("bank> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not cli.dispatch(line):
            break


if __name__ == "__main__":
    main()