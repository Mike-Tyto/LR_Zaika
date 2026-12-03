from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from .events import EventBus
from .registry import Registry

if TYPE_CHECKING:
    from .cli import CommandRegistry


class ModuleContext:

    def __init__(
        self,
        bus: EventBus,
        registry: Registry,
        cli: "CommandRegistry",
        config: dict,
    ) -> None:
        self.bus = bus
        self.registry = registry
        self.cli = cli
        self.config = config

    def for_module(self, name: str) -> dict:
        return self.config.get(name, {}) if isinstance(self.config, dict) else {}


class BankModule(Protocol):

    name: str

    def initialize(self, ctx: ModuleContext) -> None: ...