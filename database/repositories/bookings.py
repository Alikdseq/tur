"""
Репозиторий заявок (bookings). CRUD для бота и веб-панели.
Статусы: NEW, PENDING_PAYMENT, CONFIRMED, CANCELED.
"""
from datetime import datetime
from typing import Any, Optional

import asyncpg

from database.pool import _row_to_dict


class BookingsRepository:
    def __init__(self, pool: asyncpg.Pool):
        self._pool = pool

    async def get_by_id(self, booking_id: int) -> Optional[dict[str, Any]]:
        row = await self._pool.fetchrow(
            "SELECT id, tour_id, tour_date_id, user_name, phone, people_count, status, comment, "
            "chat_id, created_at, updated_at FROM bookings WHERE id = $1",
            booking_id,
        )
        return _row_to_dict(row) if row else None

    async def get_by_tour_date(self, tour_date_id: int) -> list[dict[str, Any]]:
        rows = await self._pool.fetch(
            "SELECT id, tour_id, tour_date_id, user_name, phone, people_count, status, comment, chat_id, "
            "created_at, updated_at FROM bookings WHERE tour_date_id = $1 ORDER BY created_at",
            tour_date_id,
        )
        return [_row_to_dict(r) for r in rows]

    async def list_all(
        self,
        status: Optional[str] = None,
        tour_date_id: Optional[int] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 200,
    ) -> list[dict[str, Any]]:
        use_join = date_from is not None or date_to is not None
        conditions = []
        args = []
        i = 1
        prefix = "b." if use_join else ""
        if status is not None:
            conditions.append(f"{prefix}status = ${i}")
            args.append(status)
            i += 1
        if tour_date_id is not None:
            conditions.append(f"{prefix}tour_date_id = ${i}")
            args.append(tour_date_id)
            i += 1
        if date_from is not None:
            conditions.append(f"td.date_start >= ${i}")
            args.append(date_from)
            i += 1
        if date_to is not None:
            conditions.append(f"td.date_start <= ${i}")
            args.append(date_to)
            i += 1
        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        if use_join:
            args.append(limit)
            rows = await self._pool.fetch(
                f"SELECT b.id, b.tour_id, b.tour_date_id, b.user_name, b.phone, b.people_count, b.status, b.comment, b.chat_id, "
                f"b.created_at, b.updated_at FROM bookings b JOIN tour_dates td ON b.tour_date_id = td.id {where} ORDER BY b.created_at DESC LIMIT ${i}",
                *args,
            )
        else:
            args.append(limit)
            rows = await self._pool.fetch(
                f"SELECT id, tour_id, tour_date_id, user_name, phone, people_count, status, comment, chat_id, "
                f"created_at, updated_at FROM bookings {where} ORDER BY created_at DESC LIMIT ${i}",
                *args,
            )
        return [_row_to_dict(r) for r in rows]

    async def create(
        self,
        tour_id: int,
        tour_date_id: int,
        user_name: str,
        phone: str,
        people_count: int,
        status: str = "NEW",
        comment: Optional[str] = None,
        chat_id: Optional[int] = None,
    ) -> dict[str, Any]:
        now = datetime.utcnow()
        row = await self._pool.fetchrow(
            "INSERT INTO bookings (tour_id, tour_date_id, user_name, phone, people_count, status, comment, chat_id, created_at, updated_at) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $9) "
            "RETURNING id, tour_id, tour_date_id, user_name, phone, people_count, status, comment, chat_id, created_at, updated_at",
            tour_id,
            tour_date_id,
            user_name,
            phone,
            people_count,
            status,
            comment,
            chat_id,
            now,
        )
        return _row_to_dict(row)

    async def update_status(self, booking_id: int, status: str) -> Optional[dict[str, Any]]:
        row = await self._pool.fetchrow(
            "UPDATE bookings SET status = $1, updated_at = now() WHERE id = $2 "
            "RETURNING id, tour_id, tour_date_id, user_name, phone, people_count, status, comment, chat_id, created_at, updated_at",
            status,
            booking_id,
        )
        return _row_to_dict(row) if row else None

    async def delete(self, booking_id: int) -> bool:
        result = await self._pool.execute("DELETE FROM bookings WHERE id = $1", booking_id)
        return result == "DELETE 1"

    async def count_created_today(self) -> int:
        """Количество заявок, созданных сегодня (для дашборда)."""
        row = await self._pool.fetchval(
            "SELECT count(*) FROM bookings WHERE created_at::date = current_date"
        )
        return row or 0

    async def count_created_since_days(self, days: int) -> int:
        """Количество заявок за последние N дней."""
        row = await self._pool.fetchval(
            "SELECT count(*) FROM bookings WHERE created_at >= now() - interval '1 day' * $1",
            days,
        )
        return row or 0
