"""
Репозиторий туров (tours). CRUD для бота и веб-панели.
"""
from datetime import datetime
from typing import Any, Optional

import asyncpg

from database.pool import _row_to_dict


class ToursRepository:
    def __init__(self, pool: asyncpg.Pool):
        self._pool = pool

    async def get_all(self, active_only: bool = True) -> list[dict[str, Any]]:
        if active_only:
            rows = await self._pool.fetch(
                "SELECT id, name, description, duration, price, photo_file_id, "
                "is_active, created_at, updated_at FROM tours WHERE is_active = true ORDER BY id"
            )
        else:
            rows = await self._pool.fetch(
                "SELECT id, name, description, duration, price, photo_file_id, "
                "is_active, created_at, updated_at FROM tours ORDER BY id"
            )
        return [_row_to_dict(r) for r in rows]

    async def get_by_id(self, tour_id: int) -> Optional[dict[str, Any]]:
        row = await self._pool.fetchrow(
            "SELECT id, name, description, duration, price, photo_file_id, "
            "is_active, created_at, updated_at FROM tours WHERE id = $1",
            tour_id,
        )
        return _row_to_dict(row) if row else None

    async def create(
        self,
        name: str,
        description: Optional[str] = None,
        duration: Optional[str] = None,
        price: Optional[int] = None,
        photo_file_id: Optional[str] = None,
    ) -> dict[str, Any]:
        now = datetime.utcnow()
        row = await self._pool.fetchrow(
            "INSERT INTO tours (name, description, duration, price, photo_file_id, created_at, updated_at) "
            "VALUES ($1, $2, $3, $4, $5, $6, $6) RETURNING id, name, description, duration, price, "
            "photo_file_id, is_active, created_at, updated_at",
            name,
            description,
            duration,
            price,
            photo_file_id,
            now,
        )
        return _row_to_dict(row)

    async def update(
        self,
        tour_id: int,
        *,
        name: Optional[str] = None,
        description: Optional[str] = None,
        duration: Optional[str] = None,
        price: Optional[int] = None,
        photo_file_id: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Optional[dict[str, Any]]:
        # Собираем только переданные поля
        updates = []
        args = []
        i = 1
        if name is not None:
            updates.append(f"name = ${i}")
            args.append(name)
            i += 1
        if description is not None:
            updates.append(f"description = ${i}")
            args.append(description)
            i += 1
        if duration is not None:
            updates.append(f"duration = ${i}")
            args.append(duration)
            i += 1
        if price is not None:
            updates.append(f"price = ${i}")
            args.append(price)
            i += 1
        if photo_file_id is not None:
            updates.append(f"photo_file_id = ${i}")
            args.append(photo_file_id)
            i += 1
        if is_active is not None:
            updates.append(f"is_active = ${i}")
            args.append(is_active)
            i += 1
        if not updates:
            return await self.get_by_id(tour_id)
        updates.append(f"updated_at = ${i}")
        args.append(datetime.utcnow())
        args.append(tour_id)
        row = await self._pool.fetchrow(
            f"UPDATE tours SET {', '.join(updates)} WHERE id = ${i + 1} "
            "RETURNING id, name, description, duration, price, photo_file_id, is_active, created_at, updated_at",
            *args,
        )
        return _row_to_dict(row) if row else None

    async def delete(self, tour_id: int) -> bool:
        result = await self._pool.execute("DELETE FROM tours WHERE id = $1", tour_id)
        return result == "DELETE 1"
