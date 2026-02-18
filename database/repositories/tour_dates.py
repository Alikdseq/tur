"""
Репозиторий дат туров (tour_dates). CRUD для бота и веб-панели.
"""
from datetime import datetime
from typing import Any, Optional

import asyncpg

from database.pool import _row_to_dict


class TourDatesRepository:
    def __init__(self, pool: asyncpg.Pool):
        self._pool = pool

    async def get_by_id(self, date_id: int) -> Optional[dict[str, Any]]:
        row = await self._pool.fetchrow(
            "SELECT id, tour_id, date_start, total_slots, confirmed_slots, is_visible, is_archived, "
            "created_at, updated_at FROM tour_dates WHERE id = $1",
            date_id,
        )
        return _row_to_dict(row) if row else None

    async def get_by_tour(self, tour_id: int, visible_only: bool = False) -> list[dict[str, Any]]:
        if visible_only:
            rows = await self._pool.fetch(
                "SELECT id, tour_id, date_start, total_slots, confirmed_slots, is_visible, is_archived, "
                "created_at, updated_at FROM tour_dates WHERE tour_id = $1 AND is_visible = true AND is_archived = false "
                "ORDER BY date_start",
                tour_id,
            )
        else:
            rows = await self._pool.fetch(
                "SELECT id, tour_id, date_start, total_slots, confirmed_slots, is_visible, is_archived, "
                "created_at, updated_at FROM tour_dates WHERE tour_id = $1 ORDER BY date_start",
                tour_id,
            )
        return [_row_to_dict(r) for r in rows]

    async def get_all_ordered(self, limit: int = 200, future_first: bool = True) -> list[dict[str, Any]]:
        """Все даты для админки (тур, дата, места), с именем тура не возвращаем — подставляется в маршруте."""
        order = "date_start ASC" if future_first else "date_start DESC"
        rows = await self._pool.fetch(
            "SELECT id, tour_id, date_start, total_slots, confirmed_slots, is_visible, is_archived, "
            "created_at, updated_at FROM tour_dates ORDER BY " + order + " LIMIT $1",
            limit,
        )
        return [_row_to_dict(r) for r in rows]

    async def get_visible_future(self, limit: int = 50) -> list[dict[str, Any]]:
        """Даты, видимые в боте, в будущем, с свободными местами."""
        rows = await self._pool.fetch(
            "SELECT id, tour_id, date_start, total_slots, confirmed_slots, is_visible, is_archived, "
            "created_at, updated_at FROM tour_dates "
            "WHERE is_visible = true AND is_archived = false AND date_start > now() "
            "AND (total_slots - confirmed_slots) > 0 ORDER BY date_start LIMIT $1",
            limit,
        )
        return [_row_to_dict(r) for r in rows]

    async def get_visible_by_tour(self, tour_id: int) -> list[dict[str, Any]]:
        """Даты тура, видимые в боте, в будущем."""
        rows = await self._pool.fetch(
            "SELECT id, tour_id, date_start, total_slots, confirmed_slots, is_visible, is_archived, "
            "created_at, updated_at FROM tour_dates "
            "WHERE tour_id = $1 AND is_visible = true AND is_archived = false AND date_start > now() "
            "ORDER BY date_start",
            tour_id,
        )
        return [_row_to_dict(r) for r in rows]

    async def get_visible_by_tour_and_month(
        self, tour_id: int, year: int, month: int
    ) -> list[dict[str, Any]]:
        """Даты тура за указанный месяц (видимые, не архивные) для календаря."""
        rows = await self._pool.fetch(
            "SELECT id, tour_id, date_start, total_slots, confirmed_slots, is_visible, is_archived, "
            "created_at, updated_at FROM tour_dates "
            "WHERE tour_id = $1 AND is_visible = true AND is_archived = false "
            "AND EXTRACT(YEAR FROM date_start) = $2 AND EXTRACT(MONTH FROM date_start) = $3 "
            "ORDER BY date_start",
            tour_id,
            year,
            month,
        )
        return [_row_to_dict(r) for r in rows]

    async def create(
        self,
        tour_id: int,
        date_start: datetime,
        total_slots: int,
        is_visible: bool = True,
    ) -> dict[str, Any]:
        now = datetime.utcnow()
        row = await self._pool.fetchrow(
            "INSERT INTO tour_dates (tour_id, date_start, total_slots, is_visible, created_at, updated_at) "
            "VALUES ($1, $2, $3, $4, $5, $5) "
            "RETURNING id, tour_id, date_start, total_slots, confirmed_slots, is_visible, is_archived, created_at, updated_at",
            tour_id,
            date_start,
            total_slots,
            is_visible,
            now,
        )
        return _row_to_dict(row)

    async def update(
        self,
        date_id: int,
        *,
        date_start: Optional[datetime] = None,
        total_slots: Optional[int] = None,
        is_visible: Optional[bool] = None,
        is_archived: Optional[bool] = None,
    ) -> Optional[dict[str, Any]]:
        updates = []
        args = []
        i = 1
        if date_start is not None:
            updates.append(f"date_start = ${i}")
            args.append(date_start)
            i += 1
        if total_slots is not None:
            updates.append(f"total_slots = ${i}")
            args.append(total_slots)
            i += 1
        if is_visible is not None:
            updates.append(f"is_visible = ${i}")
            args.append(is_visible)
            i += 1
        if is_archived is not None:
            updates.append(f"is_archived = ${i}")
            args.append(is_archived)
            i += 1
        if not updates:
            return await self.get_by_id(date_id)
        updates.append(f"updated_at = ${i}")
        args.append(datetime.utcnow())
        args.append(date_id)
        row = await self._pool.fetchrow(
            f"UPDATE tour_dates SET {', '.join(updates)} WHERE id = ${i + 1} "
            "RETURNING id, tour_id, date_start, total_slots, confirmed_slots, is_visible, is_archived, created_at, updated_at",
            *args,
        )
        return _row_to_dict(row) if row else None

    async def increment_confirmed_slots(self, date_id: int, delta: int) -> Optional[dict[str, Any]]:
        """Увеличить/уменьшить confirmed_slots (при подтверждении/отмене брони)."""
        row = await self._pool.fetchrow(
            "UPDATE tour_dates SET confirmed_slots = confirmed_slots + $1, updated_at = now() "
            "WHERE id = $2 RETURNING id, tour_id, date_start, total_slots, confirmed_slots, is_visible, is_archived, created_at, updated_at",
            delta,
            date_id,
        )
        return _row_to_dict(row) if row else None

    async def delete(self, date_id: int) -> bool:
        result = await self._pool.execute("DELETE FROM tour_dates WHERE id = $1", date_id)
        return result == "DELETE 1"
