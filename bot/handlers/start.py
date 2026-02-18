"""Хендлеры: приветствие, меню, FAQ и контакты. Реагируем на команды и на обычные фразы."""
import logging

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message, InlineKeyboardButton, InlineKeyboardMarkup

from bot.data.faq_contacts import CONTACTS_TEXT, FAQ_ITEMS
from bot.keyboards.main_menu import get_main_menu_keyboard

logger = logging.getLogger(__name__)

router = Router(name="start")

# Тёплое приветствие и меню сразу видно (кнопки под сообщением)
WELCOME = (
    "Здравствуйте! 👋 Рады видеть вас.\n\n"
    "Здесь вы можете посмотреть актуальные туры, ближайшие даты и оставить заявку на бронь. "
    "Заявка — это запрос на бронь; место закрепляется после оплаты.\n\n"
    "Выберите кнопку ниже — так удобнее всего."
)

HELP_TEXT = (
    "Выберите нужное действие кнопками меню под сообщением.\n\n"
    "✈️ Актуальные туры — список туров\n"
    "🗓 Ближайшие даты — когда выезды\n"
    "✅ Забронировать — оставить заявку\n"
    "Контакты и ❓ Задать вопрос — связь и ответы на вопросы"
)


@router.message(CommandStart())
@router.message(F.text.in_({"👋 Привет!", "Привет!", "Привет"}))
@router.message(F.text.lower().in_({"начать", "меню", "привет", "привет!", "здравствуйте", "хочу в тур", "покажи меню", "приступай"}))
async def cmd_start(message: Message) -> None:
    """Главное меню: приветствие и кнопки сразу видны."""
    await message.answer(WELCOME, reply_markup=get_main_menu_keyboard())


@router.message(Command("help"))
@router.message(F.text.lower().in_({"помощь", "справка", "что умеешь"}))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT, reply_markup=get_main_menu_keyboard())


@router.message(F.text == "Контакты")
@router.message(F.text.lower().in_({"контакты", "связаться", "написать", "телефон"}))
async def btn_contacts(message: Message) -> None:
    await message.answer(CONTACTS_TEXT, reply_markup=get_main_menu_keyboard())


def _faq_list_keyboard() -> InlineKeyboardMarkup:
    """Кнопки: по одной на вопрос (5.1: primary)."""
    buttons = [
        [
            InlineKeyboardButton(
                text=f"❓ {q[:48]}{'…' if len(q) > 48 else ''}",
                callback_data=f"faq_{i}",
                style="primary",
            )
        ]
        for i, (q, _) in enumerate(FAQ_ITEMS)
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(F.text == "❓ Задать вопрос")
@router.message(F.text == "Часто задаваемые вопросы")
@router.message(F.text.lower().in_({"вопросы", "faq", "часто задаваемые вопросы", "ответы на вопросы"}))
async def btn_faq(message: Message) -> None:
    await message.answer(
        "❓ <b>Часто задаваемые вопросы</b>\n\nВыберите вопрос:",
        reply_markup=_faq_list_keyboard(),
    )
    await message.answer("Или выберите действие в меню ниже:", reply_markup=get_main_menu_keyboard())


@router.callback_query(F.data.startswith("faq_"))
async def faq_show_answer(callback: CallbackQuery) -> None:
    """Раскрытие ответа на вопрос и кнопка «Назад к списку»."""
    if callback.data == "faq_back":
        await callback.message.edit_text(
            "❓ <b>Часто задаваемые вопросы</b>\n\nВыберите вопрос:",
            reply_markup=_faq_list_keyboard(),
        )
        await callback.answer()
        return
    i = int(callback.data.split("_")[1])
    if i < 0 or i >= len(FAQ_ITEMS):
        await callback.answer()
        return
    q, a = FAQ_ITEMS[i]
    back_btn = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="◀ К списку вопросов",
                    callback_data="faq_back",
                    style="primary",
                )
            ]
        ]
    )
    await callback.message.edit_text(
        f"❓ <b>{q}</b>\n\n{a}",
        reply_markup=back_btn,
    )
    await callback.answer()
