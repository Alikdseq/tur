"""Reply-клавиатура главного меню (5.1: цветные кнопки и эмодзи)."""
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="👋 Привет!", style="primary")],
            [KeyboardButton(text="✈️ Актуальные туры", style="primary")],
            [KeyboardButton(text="🗓 Ближайшие даты", style="primary")],
            [KeyboardButton(text="✅ Забронировать", style="success")],
            [
                KeyboardButton(text="Контакты", style="primary"),
                KeyboardButton(text="❓ Задать вопрос", style="primary"),
            ],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )
