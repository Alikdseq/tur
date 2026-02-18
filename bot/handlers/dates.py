"""Хендлеры: ближайшие даты, выбор даты из списка."""
import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message, InlineKeyboardButton, InlineKeyboardMarkup

from bot.keyboards.inline_tours import dates_list_keyboard
from bot.keyboards.main_menu import get_main_menu_keyboard
from bot.utils.text import safe_tour_name
from database.repositories import TourDatesRepository, ToursRepository

logger = logging.getLogger(__name__)

router = Router(name="dates")

DATES_LIMIT = 10


def _format_date_row(d: dict, tour_name: str) -> str:
    dt = d["date_start"]
    if hasattr(dt, "strftime"):
        date_str = dt.strftime("%d.%m.%Y")
    else:
        date_str = str(dt)[:10]
    free = d["total_slots"] - d["confirmed_slots"]
    return f"🗓 {date_str} — {tour_name} — свободно {free} мест"


@router.message(F.text == "🗓 Ближайшие даты")
@router.message(Command("dates"))
@router.message(F.text.lower().in_({"даты", "ближайшие даты", "когда поездки", "когда выезды", "свободные даты"}))
async def show_nearest_dates(message: Message, pool) -> None:
    dates_repo = TourDatesRepository(pool)
    tours_repo = ToursRepository(pool)
    dates = await dates_repo.get_visible_future(limit=DATES_LIMIT)
    if not dates:
        await message.answer(
            "Пока нет ближайших дат с свободными местами.",
            reply_markup=get_main_menu_keyboard(),
        )
        return
    tour_ids = {d["tour_id"] for d in dates}
    tour_names = {}
    for tid in tour_ids:
        t = await tours_repo.get_by_id(tid)
        if t:
            tour_names[tid] = safe_tour_name(t.get("name"))
    lines = [_format_date_row(d, tour_names.get(d["tour_id"], "Тур")) for d in dates]
    await message.answer(
        "Ближайшие даты с свободными местами:\n\n" + "\n".join(lines),
        reply_markup=get_main_menu_keyboard(),
    )
    await message.answer(
        "Выберите дату:",
        reply_markup=dates_list_keyboard(dates, tour_names),
    )


def _quick_book_keyboard(date_id: int) -> InlineKeyboardMarkup:
    """Кнопка «Забронировать» сразу после выбора даты — тур и дата уже запомнены."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Забронировать",
                    callback_data=f"quickbook_{date_id}",
                    style="success",
                )
            ]
        ]
    )


@router.callback_query(F.data.startswith("seldate_"))
async def on_select_date(callback: CallbackQuery, pool) -> None:
    """Пользователь выбрал дату из списка «Ближайшие даты» — показываем кнопку брони с запомненным туром/датой."""
    date_id = int(callback.data.split("_")[1])
    dates_repo = TourDatesRepository(pool)
    tours_repo = ToursRepository(pool)
    date_row = await dates_repo.get_by_id(date_id)
    if not date_row:
        await callback.answer("Дата не найдена.")
        return
    tour = await tours_repo.get_by_id(date_row["tour_id"])
    tour_name = safe_tour_name(tour.get("name") if tour else None)
    free = date_row["total_slots"] - date_row["confirmed_slots"]
    dt = date_row["date_start"]
    date_str = dt.strftime("%d.%m.%Y") if hasattr(dt, "strftime") else str(dt)[:10]
    await callback.message.answer(
        f"✅ Вы выбрали дату: <b>{date_str}</b>\n"
        f"Тур: <b>{tour_name}</b>\n"
        f"Свободно мест: {free}\n\n"
        "Чтобы оформить заявку (запрос на бронь), нажмите кнопку ниже. Место закрепляется после оплаты.",
        reply_markup=get_main_menu_keyboard(),
    )
    await callback.message.answer(
        "Оформить заявку на эту дату:",
        reply_markup=_quick_book_keyboard(date_id),
    )
    await callback.answer()
