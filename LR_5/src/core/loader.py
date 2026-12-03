from __future__ import annotations

import logging
from importlib.metadata import entry_points
from typing import Iterable

from .module import BankModule, ModuleContext

logger = logging.getLogger(__name__)


def _load_from_entry_points() -> dict[str, BankModule]:
    modules: dict[str, BankModule] = {}
    try:
        eps = entry_points(group="bank.modules")
    except Exception:
        eps = []
    for ep in eps:
        try:
            factory = ep.load()
            mod = factory() if callable(factory) else factory
            modules[ep.name] = mod
            logger.debug("loaded entry_point %s", ep.name)
        except Exception as exc:
            logger.warning("Не удалось загрузить %s: %s", ep.name, exc)
    return modules


def load_modules(order: Iterable[str], fallback: dict[str, BankModule]) -> list[BankModule]:
    loaded = _load_from_entry_points()
    result: list[BankModule] = []
    for name in order:
        mod = loaded.get(name) or fallback.get(name)
        if mod is None:
            logger.warning("Модуль '%s' не найден — пропускаем", name)
            continue
        result.append(mod)
    return result


def init_modules(modules: Iterable[BankModule], ctx: ModuleContext) -> None:
    for mod in modules:
        logger.info("init module: %s", mod.name)
        mod.initialize(ctx)