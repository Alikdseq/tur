"""
6.1. Тесты репозиториев (CRUD). Требуют PostgreSQL (см. conftest).
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from database.repositories import (
    BookingsRepository,
    TourDatesRepository,
    ToursRepository,
    UsersRepository,
)

MSK = ZoneInfo("Europe/Moscow")


@pytest.mark.asyncio
class TestToursRepository:
    """CRUD туров."""

    async def test_create_and_get_by_id(self, pool):
        repo = ToursRepository(pool)
        created = await repo.create(
            name="Тест-тур",
            description="Описание",
            duration="2 дня",
            price=5000,
        )
        assert created["id"]
        assert created["name"] == "Тест-тур"
        assert created["is_active"] is True
        row = await repo.get_by_id(created["id"])
        assert row is not None
        assert row["name"] == "Тест-тур"
        await repo.delete(created["id"])

    async def test_update_and_get_all(self, pool):
        repo = ToursRepository(pool)
        created = await repo.create(name="Тур до правки", price=1000)
        updated = await repo.update(created["id"], name="Тур после правки", price=2000)
        assert updated["name"] == "Тур после правки"
        assert updated["price"] == 2000
        all_tours = await repo.get_all(active_only=False)
        ids = [t["id"] for t in all_tours]
        assert created["id"] in ids
        await repo.delete(created["id"])

    async def test_deactivate(self, pool):
        repo = ToursRepository(pool)
        created = await repo.create(name="Тур деакт", price=1)
        await repo.update(created["id"], is_active=False)
        row = await repo.get_by_id(created["id"])
        assert row["is_active"] is False
        active_only = await repo.get_all(active_only=True)
        assert created["id"] not in [t["id"] for t in active_only]
        await repo.delete(created["id"])


@pytest.mark.asyncio
class TestTourDatesRepository:
    """CRUD дат туров и increment_confirmed_slots."""

    async def test_create_get_increment_slots(self, pool):
        tours_repo = ToursRepository(pool)
        tour = await tours_repo.create(name="Тур для дат", price=1)
        repo = TourDatesRepository(pool)
        start = datetime.now(MSK) + timedelta(days=30)
        created = await repo.create(tour_id=tour["id"], date_start=start, total_slots=5)
        assert created["total_slots"] == 5
        assert created["confirmed_slots"] == 0
        row = await repo.get_by_id(created["id"])
        assert row is not None
        updated = await repo.increment_confirmed_slots(created["id"], 1)
        assert updated["confirmed_slots"] == 1
        updated = await repo.increment_confirmed_slots(created["id"], -1)
        assert updated["confirmed_slots"] == 0
        await repo.delete(created["id"])
        await tours_repo.delete(tour["id"])

    async def test_get_visible_future_only_with_free_slots(self, pool):
        tours_repo = ToursRepository(pool)
        tour = await tours_repo.create(name="Тур видимость", price=1)
        repo = TourDatesRepository(pool)
        start = datetime.now(MSK) + timedelta(days=60)
        d1 = await repo.create(tour_id=tour["id"], date_start=start, total_slots=3)
        await repo.increment_confirmed_slots(d1["id"], 3)
        future = await repo.get_visible_future(limit=10)
        ids = [r["id"] for r in future]
        assert d1["id"] not in ids
        await repo.delete(d1["id"])
        await tours_repo.delete(tour["id"])


@pytest.mark.asyncio
class TestBookingsRepository:
    """CRUD заявок и смена статуса."""

    async def test_create_update_status(self, pool):
        tours_repo = ToursRepository(pool)
        tour = await tours_repo.create(name="Тур заявки", price=1)
        dates_repo = TourDatesRepository(pool)
        start = datetime.now(MSK) + timedelta(days=45)
        date_row = await dates_repo.create(
            tour_id=tour["id"], date_start=start, total_slots=10
        )
        repo = BookingsRepository(pool)
        created = await repo.create(
            tour_id=tour["id"],
            tour_date_id=date_row["id"],
            user_name="Тест",
            phone="+79001234567",
            people_count=2,
            status="PENDING_PAYMENT",
        )
        assert created["status"] == "PENDING_PAYMENT"
        updated = await repo.update_status(created["id"], "CONFIRMED")
        assert updated["status"] == "CONFIRMED"
        by_id = await repo.get_by_id(created["id"])
        assert by_id["status"] == "CONFIRMED"
        await repo.delete(created["id"])
        await dates_repo.delete(date_row["id"])
        await tours_repo.delete(tour["id"])

    async def test_list_all_filter_by_status(self, pool):
        tours_repo = ToursRepository(pool)
        tour = await tours_repo.create(name="Тур фильтр", price=1)
        dates_repo = TourDatesRepository(pool)
        start = datetime.now(MSK) + timedelta(days=50)
        date_row = await dates_repo.create(
            tour_id=tour["id"], date_start=start, total_slots=5
        )
        repo = BookingsRepository(pool)
        b1 = await repo.create(
            tour_id=tour["id"],
            tour_date_id=date_row["id"],
            user_name="A",
            phone="+1",
            people_count=1,
            status="NEW",
        )
        b2 = await repo.create(
            tour_id=tour["id"],
            tour_date_id=date_row["id"],
            user_name="B",
            phone="+2",
            people_count=1,
            status="CONFIRMED",
        )
        only_new = await repo.list_all(status="NEW", limit=10)
        assert any(x["id"] == b1["id"] for x in only_new)
        assert not any(x["id"] == b2["id"] for x in only_new)
        await repo.delete(b1["id"])
        await repo.delete(b2["id"])
        await dates_repo.delete(date_row["id"])
        await tours_repo.delete(tour["id"])


@pytest.mark.asyncio
class TestUsersRepository:
    """CRUD пользователей (get_by_chat_id, get_or_create, update, list_all)."""

    async def test_get_or_create_and_update(self, pool):
        repo = UsersRepository(pool)
        chat_id = 999999999
        created = await repo.get_or_create(chat_id=chat_id, name="Юзер", phone="+7999")
        assert created["chat_id"] == chat_id
        assert created["name"] == "Юзер"
        again = await repo.get_or_create(chat_id=chat_id)
        assert again["chat_id"] == chat_id
        updated = await repo.update(chat_id, name="Юзер Обновлён")
        assert updated["name"] == "Юзер Обновлён"
        row = await repo.get_by_chat_id(chat_id)
        assert row["name"] == "Юзер Обновлён"
        async with pool.acquire() as conn:
            await conn.execute("DELETE FROM users WHERE chat_id = $1", chat_id)

    async def test_list_all(self, pool):
        repo = UsersRepository(pool)
        users = await repo.list_all(limit=5)
        assert isinstance(users, list)
