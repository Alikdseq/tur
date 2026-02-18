"""Inline-клавиатуры для туров и дат (5.1: эмодзи и стили)."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.utils.text import safe_tour_name


def tours_list_keyboard(tours: list[dict]) -> InlineKeyboardMarkup:
    """Список туров: по одной кнопке на тур."""
    builder = InlineKeyboardBuilder()
    for t in tours:
        name = safe_tour_name(t.get("name"))
        builder.button(
            text=f"✈️ {name}",
            callback_data=f"tour_{t['id']}",
            style="primary",
        )
    builder.adjust(1)
    return builder.as_markup()


def tour_detail_keyboard(tour_id: int) -> InlineKeyboardMarkup:
    """Под карточкой тура: Выбрать дату, Забронировать."""
    builder = InlineKeyboardBuilder()
    builder.button(
        text="🗓 Выбрать дату",
        callback_data=f"date_tour_{tour_id}",
        style="primary",
    )
    builder.button(
        text="✅ Забронировать",
        callback_data=f"book_tour_{tour_id}",
        style="success",
    )
    builder.adjust(1)
    return builder.as_markup()


def dates_list_keyboard(dates: list[dict], tour_names: dict[int, str]) -> InlineKeyboardMarkup:
    """Список ближайших дат: кнопка на каждую дату (🔥 мало мест)."""
    builder = InlineKeyboardBuilder()
    for d in dates:
        free = d["total_slots"] - d["confirmed_slots"]
        name = safe_tour_name(tour_names.get(d["tour_id"]))
        dt = d["date_start"]
        if hasattr(dt, "strftime"):
            date_str = dt.strftime("%d.%m.%Y")
        else:
            date_str = str(dt)[:10]
        text = f"{date_str} — {name} — {free} мест"
        if free <= 3 and free > 0:
            text = f"🔥 {text}"
        elif free <= 0:
            text = f"❌ {text}"
        builder.button(text=text, callback_data=f"seldate_{d['id']}", style="primary")
    builder.adjust(1)
    return builder.as_markup()
