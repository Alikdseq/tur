"""Интерактивный календарь: показ при «Выбрать дату», навигация по месяцам, выбор даты."""
import logging
from datetime import date

from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.handlers.dates import _quick_book_keyboard
from bot.keyboards.calendar import get_calendar_caption, get_calendar_keyboard
from bot.utils.text import safe_tour_name
from database.repositories import TourDatesRepository, ToursRepository

logger = logging.getLogger(__name__)

router = Router(name="calendar")


def _build_calendar_message(tour_id: int, year: int, month: int, dates_in_month: list, tour_name: str):
    """Собирает текст и клавиатуру календаря."""
    keyboard = get_calendar_keyboard(tour_id, year, month, dates_in_month)
    text = get_calendar_caption(tour_name)
    return text, keyboard


@router.callback_query(F.data.startswith("date_tour_"))
async def on_choose_date(callback: CallbackQuery, pool) -> None:
    """Кнопка «Выбрать дату» под карточкой тура — отправляем новое сообщение с календарём."""
    tour_id = int(callback.data.split("_")[2])
    today = date.today()
    repo = TourDatesRepository(pool)
    tours_repo = ToursRepository(pool)
    tour = await tours_repo.get_by_id(tour_id)
    tour_name = safe_tour_name(tour.get("name") if tour else None)
    dates_in_month = await repo.get_visible_by_tour_and_month(tour_id, today.year, today.month)
    text, keyboard = _build_calendar_message(tour_id, today.year, today.month, dates_in_month, tour_name)
    await callback.message.answer(text, reply_markup=keyboard)
    await callback.answer()


async def _edit_calendar(callback: CallbackQuery, tour_id: int, year: int, month: int, pool) -> None:
    """Обновляет уже отправленное сообщение с календарём (навигация по месяцам)."""
    repo = TourDatesRepository(pool)
    tours_repo = ToursRepository(pool)
    tour = await tours_repo.get_by_id(tour_id)
    tour_name = safe_tour_name(tour.get("name") if tour else None)
    dates_in_month = await repo.get_visible_by_tour_and_month(tour_id, year, month)
    text, keyboard = _build_calendar_message(tour_id, year, month, dates_in_month, tour_name)
    try:
        await callback.message.edit_text(text, reply_markup=keyboard)
    except Exception:
        await callback.message.edit_reply_markup(reply_markup=keyboard)


@router.callback_query(F.data.startswith("cal_nav_"))
async def on_calendar_nav(callback: CallbackQuery, pool) -> None:
    """Переключение месяца: ‹ или ›."""
    parts = callback.data.split("_")
    tour_id = int(parts[2])
    year = int(parts[3])
    month = int(parts[4])
    await _edit_calendar(callback, tour_id, year, month, pool)
    await callback.answer()


@router.callback_query(F.data.startswith("cal_sel_"))
async def on_calendar_select_date(callback: CallbackQuery, pool) -> None:
    """Пользователь выбрал дату в календаре тура — показываем кнопку «Забронировать», тур и дата запомнены."""
    date_id = int(callback.data.split("_")[2])
    repo = TourDatesRepository(pool)
    tours_repo = ToursRepository(pool)
    date_row = await repo.get_by_id(date_id)
    if not date_row:
        await callback.answer("Дата недоступна.")
        return
    tour = await tours_repo.get_by_id(date_row["tour_id"])
    tour_name = safe_tour_name(tour.get("name") if tour else None)
    free = date_row["total_slots"] - date_row["confirmed_slots"]
    dt = date_row["date_start"]
    date_str = dt.strftime("%d.%m.%Y") if hasattr(dt, "strftime") else str(dt)[:10]
    text = (
        f"✅ Вы выбрали дату: <b>{date_str}</b>\n\n"
        f"Тур: {tour_name}\n"
        f"Свободно мест: {free}\n\n"
        "Чтобы оформить заявку (запрос на бронь), нажмите кнопку ниже. Место закрепляется после оплаты."
    )
    await callback.message.edit_text(text, reply_markup=_quick_book_keyboard(date_id))
    await callback.answer()


@router.callback_query(F.data == "cal_no")
async def on_calendar_no_slots(callback: CallbackQuery) -> None:
    """На выбранную дату нет свободных мест."""
    await callback.answer("На эту дату нет свободных мест", show_alert=True)


@router.callback_query(F.data == "cal_nop")
async def on_calendar_nop(callback: CallbackQuery) -> None:
    """Пустая кнопка (день без тура, легенда) — просто закрываем всплывающее уведомление."""
    await callback.answer()
