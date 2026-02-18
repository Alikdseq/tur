"""Клавиатура для уведомления админа о новой заявке (5.1: success/danger)."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def admin_booking_keyboard(booking_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Отметить как оплачено",
                    callback_data=f"pay_{booking_id}",
                    style="success",
                ),
                InlineKeyboardButton(
                    text="🗑 Отменить заявку",
                    callback_data=f"cancel_{booking_id}",
                    style="danger",
                ),
            ],
        ]
    )
