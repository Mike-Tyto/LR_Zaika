from __future__ import annotations

import logging
from typing import Callable

logger = logging.getLogger(__name__)

Command = Callable[[list[str]], None]


class CommandRegistry:
    def __init__(self) -> None:
        self._commands: dict[str, Command] = {}
        self._help: dict[str, str] = {}

    def register(self, name: str, handler: Command, help_text: str = "") -> None:
        if name in self._commands:
            logger.warning("Команда '%s' уже зарегистрирована", name)
            return
        self._commands[name] = handler
        self._help[name] = help_text

    def dispatch(self, line: str) -> bool:
        parts = line.strip().split()
        if not parts:
            return True
        name, args = parts[0], parts[1:]
        if name in {"help", "?"}:
            for cmd, txt in sorted(self._help.items()):
                print(f"  {cmd:20s} {txt}")
            return True
        if name in {"exit", "quit", "q"}:
            return False
        handler = self._commands.get(name)
        if not handler:
            print(f"Неизвестная команда: {name}. help — список.")
            return True
        try:
            handler(args)
        except Exception as exc:
            logger.exception("Ошибка команды %s", name)
            print(f"Ошибка: {exc}")
        return True