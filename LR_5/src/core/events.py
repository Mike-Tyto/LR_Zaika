from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any, Callable, DefaultDict

logger = logging.getLogger(__name__)

Handler = Callable[[dict[str, Any]], None]


class OperationRejected(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class EventBus:
    def __init__(self) -> None:
        self._subscribers: DefaultDict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, event: str, handler: Handler) -> None:
        self._subscribers[event].append(handler)
        logger.debug("subscribe %s -> %s", event, handler)

    def publish(self, event: str, payload: dict[str, Any]) -> None:
        logger.debug("publish %s %s", event, payload)
        for handler in list(self._subscribers[event]):
            handler(payload)