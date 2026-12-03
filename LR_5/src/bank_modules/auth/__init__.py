from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from core.events import OperationRejected
from core.module import ModuleContext
from core.protocols import AuthAPI, Repository
from core.schemas import UserLoggedInPayload, UserRegisteredPayload

logger = logging.getLogger(__name__)


class LoginInput(BaseModel):
    login: str = Field(min_length=3, max_length=32)
    role: str = "client"


class AuthService:
    def __init__(self, repo: Repository) -> None:
        self.repo = repo
        self._session: dict | None = None

    def register(self, login: str, role: str = "client") -> dict:
        data = LoginInput(login=login, role=role)
        if any(u["login"] == data.login for u in self.repo.all("users")):
            raise OperationRejected(f"Логин '{data.login}' занят")
        user = {
            "user_id": str(uuid.uuid4()),
            "login": data.login,
            "role": data.role,
        }
        self.repo.put("users", user["user_id"], user)
        return user

    def login(self, login: str) -> dict:
        for u in self.repo.all("users"):
            if u["login"] == login:
                self._session = u
                return u
        raise OperationRejected(f"Пользователь '{login}' не найден")

    def logout(self) -> None:
        self._session = None

    def current_user(self) -> dict | None:
        return self._session

    def require_role(self, role: str) -> None:
        if not self._session:
            raise OperationRejected("Сначала войдите")
        if self._session["role"] != role:
            raise OperationRejected(f"Требуется роль '{role}'")


class AuthModule:
    name = "auth"

    def initialize(self, ctx: ModuleContext) -> None:
        repo = ctx.registry.get(Repository)
        service = AuthService(repo)
        ctx.registry.register(AuthAPI, service)

        def cmd_register(args: list[str]) -> None:
            if not args:
                raise ValueError("usage: register <login> [client|admin]")
            login = args[0]
            role = args[1] if len(args) > 1 else "client"
            user = service.register(login, role)
            payload = UserRegisteredPayload(user_id=user["user_id"], login=login, role=role).model_dump()
            ctx.bus.publish("user.registered", payload)
            print(f"OK: зарегистрирован {login} ({role})")

        def cmd_login(args: list[str]) -> None:
            if not args:
                raise ValueError("usage: login <login>")
            user = service.login(args[0])
            payload = UserLoggedInPayload(
                user_id=user["user_id"], ts=datetime.now(timezone.utc)
            ).model_dump()
            ctx.bus.publish("user.logged_in", payload)
            print(f"OK: вошёл {user['login']} ({user['role']})")

        def cmd_logout(_args: list[str]) -> None:
            service.logout()
            print("OK: вы вышли")

        def cmd_whoami(_args: list[str]) -> None:
            u = service.current_user()
            print("(гость)" if not u else f"{u['login']} ({u['role']})")

        ctx.cli.register("register", cmd_register, "register <login> [role]")
        ctx.cli.register("login", cmd_login, "login <login>")
        ctx.cli.register("logout", cmd_logout, "logout")
        ctx.cli.register("whoami", cmd_whoami, "whoami — текущий пользователь")


def module() -> AuthModule:
    return AuthModule()