"""Хендлеры: актуальные туры, деталь тура, callback выбора тура."""
import logging
from pathlib import Path

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiogram.types import FSInputFile

from bot.keyboards.inline_tours import tour_detail_keyboard, tours_list_keyboard
from bot.keyboards.main_menu import get_main_menu_keyboard
from bot.utils.text import safe_tour_name
from config import get_settings
from database.repositories import ToursRepository

logger = logging.getLogger(__name__)

router = Router(name="tours")

# Папка с загруженными фото туров (как в web_admin)
TOUR_PHOTOS_DIR = Path(__file__).resolve().parent.parent.parent / "web_admin" / "static" / "uploads" / "tours"


def _format_tour_detail(t: dict) -> str:
    """Текст под фото: название, описание, длительность, цена."""
    name = safe_tour_name(t.get("name"))
    parts = [f"<b>{name}</b>"]
    if t.get("description"):
        parts.append(t["description"])
    if t.get("duration"):
        parts.append(f"⏱ {t['duration']}")
    if t.get("price"):
        parts.append(f"💰 {t['price']:,} ₽".replace(",", " "))
    return "\n\n".join(parts)


def _get_photo_input(photo_value: str):
    """
    Возвращает то, что можно передать в answer_photo: URL (str), FSInputFile или None.
    Для пути /static/uploads/tours/xxx пробуем отправить файл с диска (работает при локальном запуске).
    """
    if not photo_value:
        return None
    # Путь загруженного фото — пробуем отправить файлом с диска
    if photo_value.startswith("/static/uploads/tours/"):
        filename = photo_value.split("/")[-1]
        file_path = TOUR_PHOTOS_DIR / filename
        if file_path.is_file():
            return FSInputFile(file_path)
        # иначе попробуем по URL
        base = (get_settings().WEB_APP_URL or "").rstrip("/")
        if base and "localhost" not in base:
            return base + photo_value
        return None
    # Полный URL
    if photo_value.startswith("http://") or photo_value.startswith("https://"):
        return photo_value
    # Относительный путь — собираем URL или пробуем файл с диска
    if photo_value.startswith("/") and not photo_value.startswith("//"):
        base = (get_settings().WEB_APP_URL or "").rstrip("/")
        if base and "localhost" not in base:
            return base + photo_value
        if photo_value.startswith("/static/uploads/tours/"):
            filename = photo_value.split("/")[-1]
            file_path = TOUR_PHOTOS_DIR / filename
            if file_path.is_file():
                return FSInputFile(file_path)
        return None
    # Telegram file_id
    return photo_value


@router.message(F.text == "✈️ Актуальные туры")
@router.message(Command("tours"))
@router.message(F.text.lower().in_({"туры", "актуальные туры", "покажи туры", "список туров", "какие туры есть"}))
async def show_tours_list(message: Message, pool) -> None:
    repo = ToursRepository(pool)
    tours = await repo.get_all(active_only=True)
    if not tours:
        await message.answer(
            "Пока нет доступных туров. Загляните позже.",
            reply_markup=get_main_menu_keyboard(),
        )
        return
    await message.answer(
        "Выберите тур:",
        reply_markup=get_main_menu_keyboard(),
    )
    await message.answer(
        "📋 Актуальные туры:",
        reply_markup=tours_list_keyboard(tours),
    )


@router.callback_query(F.data.startswith("tour_"))
async def show_tour_detail(callback: CallbackQuery, pool) -> None:
    tour_id = int(callback.data.split("_")[1])
    repo = ToursRepository(pool)
    tour = await repo.get_by_id(tour_id)
    if not tour:
        await callback.answer("Тур не найден.")
        return
    text = _format_tour_detail(tour)
    keyboard = tour_detail_keyboard(tour_id)
    photo_value = tour.get("photo_file_id")
    photo_input = _get_photo_input(photo_value) if photo_value else None
    if callback.message:
        if photo_input:
            try:
                await callback.message.answer_photo(
                    photo=photo_input,
                    caption=text,
                    reply_markup=keyboard,
                )
            except Exception as e:
                logger.warning("Не удалось отправить фото тура: %s", e)
                await callback.message.answer(text, reply_markup=keyboard)
        else:
            await callback.message.answer(text, reply_markup=keyboard)
    await callback.answer()
