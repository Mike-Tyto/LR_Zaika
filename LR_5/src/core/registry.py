from __future__ import annotations

import logging
from typing import Any, Type

logger = logging.getLogger(__name__)


class Registry:
    def __init__(self) -> None:
        self._services: dict[Type[Any], Any] = {}

    def register(self, protocol: Type[Any], instance: Any) -> None:
        self._services[protocol] = instance
        logger.debug("registered %s -> %s", protocol.__name__, instance)

    def get(self, protocol: Type[Any]) -> Any:
        if protocol not in self._services:
            raise LookupError(f"Сервис {protocol.__name__} не зарегистрирован")
        return self._services[protocol]

    def try_get(self, protocol: Type[Any]) -> Any | None:
        return self._services.get(protocol)