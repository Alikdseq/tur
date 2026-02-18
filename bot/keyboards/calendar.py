"""
Интерактивный календарь выбора даты тура.
Подсветка: свободно (кнопка), мало мест 🔥, нет мест ❌.
"""
import calendar
from datetime import date
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

# Порог «мало мест» для отображения 🔥
FEW_SLOTS_THRESHOLD = 3

MONTH_NAMES = (
    "",
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
)

WEEKDAY_HEADERS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


def _day_to_info(dates_in_month: list[dict]) -> dict[int, dict[str, Any]]:
    """Словарь: день месяца -> {date_id, free_slots}."""
    result = {}
    for d in dates_in_month:
        dt = d["date_start"]
        day = dt.day if hasattr(dt, "day") else int(str(dt)[8:10])
        free = d["total_slots"] - d["confirmed_slots"]
        result[day] = {"date_id": d["id"], "free_slots": free}
    return result


def get_calendar_keyboard(
    tour_id: int,
    year: int,
    month: int,
    dates_in_month: list[dict],
) -> InlineKeyboardMarkup:
    """
    Собирает клавиатуру календаря на один месяц.
    - Навигация: ‹ предыдущий месяц | Месяц год | следующий месяц ›
    - Строка дней недели
    - Сетка дней: доступно (число или число🔥), нет мест (число❌), пусто (·)
    """
    builder = InlineKeyboardBuilder()
    day_info = _day_to_info(dates_in_month)

    # Навигация по месяцам
    prev_y, prev_m = (year, month - 1) if month > 1 else (year - 1, 12)
    next_y, next_m = (year, month + 1) if month < 12 else (year + 1, 1)
    month_title = f"{MONTH_NAMES[month]} {year}"

    builder.row(
        InlineKeyboardButton(
            text="‹",
            callback_data=f"cal_nav_{tour_id}_{prev_y}_{prev_m}",
        ),
        InlineKeyboardButton(
            text=month_title,
            callback_data="cal_nop",
        ),
        InlineKeyboardButton(
            text="›",
            callback_data=f"cal_nav_{tour_id}_{next_y}_{next_m}",
        ),
    )

    # Заголовок дней недели (короткие подписи)
    builder.row(
        *[InlineKeyboardButton(text=w, callback_data="cal_nop") for w in WEEKDAY_HEADERS],
    )

    # Сетка дней (пн = 0, вс = 6)
    first_weekday, ndays = calendar.monthrange(year, month)
    # first_weekday в calendar: 0 = пн
    cells = []
    # Пустые ячейки до первого дня
    for _ in range(first_weekday):
        cells.append(InlineKeyboardButton(text="·", callback_data="cal_nop"))
    for day in range(1, ndays + 1):
        info = day_info.get(day)
        if info is None:
            cells.append(InlineKeyboardButton(text="·", callback_data="cal_nop"))
        elif info["free_slots"] <= 0:
            cells.append(
                InlineKeyboardButton(
                    text=f"{day}❌",
                    callback_data="cal_no",
                    style="danger",
                ),
            )
        elif info["free_slots"] <= FEW_SLOTS_THRESHOLD:
            cells.append(
                InlineKeyboardButton(
                    text=f"{day}🔥",
                    callback_data=f"cal_sel_{info['date_id']}",
                    style="primary",
                ),
            )
        else:
            cells.append(
                InlineKeyboardButton(
                    text=str(day),
                    callback_data=f"cal_sel_{info['date_id']}",
                    style="primary",
                ),
            )
    # Добить строку до кратного 7
    remainder = len(cells) % 7
    if remainder:
        for _ in range(7 - remainder):
            cells.append(InlineKeyboardButton(text="·", callback_data="cal_nop"))

    # По 7 кнопок в ряд
    for i in range(0, len(cells), 7):
        builder.row(*cells[i : i + 7])

    return builder.as_markup()


def get_calendar_caption(tour_name: str) -> str:
    """Текст над календарём и подсказка по обозначениям."""
    return (
        f"🗓 <b>Выберите дату</b>\n\n"
        f"Тур: {tour_name}\n\n"
        "· даты без тура   🔥 мало мест   ❌ нет мест"
    )
