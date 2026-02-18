"""
Репозиторий пользователей (users). CRUD для бота и веб-панели.
"""
from datetime import datetime
from typing import Any, Optional

import asyncpg

from database.pool import _row_to_dict


class UsersRepository:
    def __init__(self, pool: asyncpg.Pool):
        self._pool = pool

    async def get_by_chat_id(self, chat_id: int) -> Optional[dict[str, Any]]:
        row = await self._pool.fetchrow(
            "SELECT chat_id, name, phone, created_at, updated_at FROM users WHERE chat_id = $1",
            chat_id,
        )
        return _row_to_dict(row) if row else None

    async def get_or_create(self, chat_id: int, name: Optional[str] = None, phone: Optional[str] = None) -> dict[str, Any]:
        row = await self._pool.fetchrow(
            "SELECT chat_id, name, phone, created_at, updated_at FROM users WHERE chat_id = $1",
            chat_id,
        )
        if row:
            return _row_to_dict(row)
        now = datetime.utcnow()
        row = await self._pool.fetchrow(
            "INSERT INTO users (chat_id, name, phone, created_at, updated_at) VALUES ($1, $2, $3, $4, $4) "
            "RETURNING chat_id, name, phone, created_at, updated_at",
            chat_id,
            name,
            phone,
            now,
        )
        return _row_to_dict(row)

    async def update(self, chat_id: int, *, name: Optional[str] = None, phone: Optional[str] = None) -> Optional[dict[str, Any]]:
        updates = []
        args = []
        i = 1
        if name is not None:
            updates.append(f"name = ${i}")
            args.append(name)
            i += 1
        if phone is not None:
            updates.append(f"phone = ${i}")
            args.append(phone)
            i += 1
        if not updates:
            return await self.get_by_chat_id(chat_id)
        updates.append(f"updated_at = ${i}")
        args.append(datetime.utcnow())
        args.append(chat_id)
        row = await self._pool.fetchrow(
            f"UPDATE users SET {', '.join(updates)} WHERE chat_id = ${i + 1} "
            "RETURNING chat_id, name, phone, created_at, updated_at",
            *args,
        )
        return _row_to_dict(row) if row else None

    async def list_all(self, limit: int = 500) -> list[dict[str, Any]]:
        rows = await self._pool.fetch(
            "SELECT chat_id, name, phone, created_at, updated_at FROM users ORDER BY updated_at DESC LIMIT $1",
            limit,
        )
        return [_row_to_dict(r) for r in rows]

    async def delete(self, chat_id: int) -> bool:
        result = await self._pool.execute("DELETE FROM users WHERE chat_id = $1", chat_id)
        return result == "DELETE 1"
