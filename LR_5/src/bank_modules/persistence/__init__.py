from __future__ import annotations

import json
import logging
import sqlite3
from pathlib import Path
from typing import Any

from core.module import ModuleContext
from core.protocols import Repository

logger = logging.getLogger(__name__)


class MemoryRepository:
    def __init__(self) -> None:
        self._data: dict[str, dict[str, dict[str, Any]]] = {}

    def put(self, collection: str, key: str, value: dict[str, Any]) -> None:
        self._data.setdefault(collection, {})[key] = dict(value)

    def get(self, collection: str, key: str) -> dict[str, Any] | None:
        return self._data.get(collection, {}).get(key)

    def all(self, collection: str) -> list[dict[str, Any]]:
        return list(self._data.get(collection, {}).values())


class JsonRepository(MemoryRepository):
    def __init__(self, path: str | Path) -> None:
        super().__init__()
        self.path = Path(path)
        if self.path.exists():
            try:
                self._data = json.loads(self.path.read_text(encoding="utf-8"))
                logger.info("Loaded JSON repo: %s", self.path)
            except Exception:
                logger.exception("Не удалось прочитать %s", self.path)

    def _flush(self) -> None:
        self.path.write_text(
            json.dumps(self._data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def put(self, collection: str, key: str, value: dict[str, Any]) -> None:
        super().put(collection, key, value)
        self._flush()


class SqliteRepository:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        self.conn = sqlite3.connect(self.path)
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS kv "
            "(collection TEXT, key TEXT, value TEXT, PRIMARY KEY (collection, key))"
        )
        self.conn.commit()

    def put(self, collection: str, key: str, value: dict[str, Any]) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO kv VALUES (?, ?, ?)",
            (collection, key, json.dumps(value, ensure_ascii=False, default=str)),
        )
        self.conn.commit()

    def get(self, collection: str, key: str) -> dict[str, Any] | None:
        cur = self.conn.execute(
            "SELECT value FROM kv WHERE collection=? AND key=?", (collection, key)
        )
        row = cur.fetchone()
        return json.loads(row[0]) if row else None

    def all(self, collection: str) -> list[dict[str, Any]]:
        cur = self.conn.execute("SELECT value FROM kv WHERE collection=?", (collection,))
        return [json.loads(r[0]) for r in cur.fetchall()]


class PersistenceModule:
    name = "persistence"

    def initialize(self, ctx: ModuleContext) -> None:
        cfg = ctx.for_module("persistence")
        backend = cfg.get("backend", "memory")
        path = cfg.get("path", "bank_data.json")
        if backend == "json":
            repo: Repository = JsonRepository(path)
        elif backend == "sqlite":
            repo = SqliteRepository(path)
        else:
            repo = MemoryRepository()
        ctx.registry.register(Repository, repo)
        logger.info("Persistence backend = %s", backend)


def module() -> PersistenceModule:
    return PersistenceModule()