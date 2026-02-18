"""
Сборка бота: Bot, Dispatcher, роутеры, middlewares.
Используется из main.py для вебхука и установки команд.
"""
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.types import BotCommand

from bot.handlers import start, tours, dates, calendar as calendar_handlers, booking, admin, fallback
from bot.middlewares.error_mw import ErrorMiddleware
from bot.middlewares.logging_mw import LoggingMiddleware

logger = logging.getLogger(__name__)

BOT_COMMANDS = [
    BotCommand(command="start", description="Привет! Приступай"),
    BotCommand(command="help", description="Справка"),
    BotCommand(command="tours", description="Актуальные туры"),
    BotCommand(command="dates", description="Ближайшие даты"),
]


def create_bot(token: str) -> Bot:
    return Bot(
        token=token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher(
    admin_chat_id: int = 0,
    redis_url: str | None = None,
    use_redis_fsm: bool = True,
) -> Dispatcher:
    """
    Создаёт Dispatcher.
    Если use_redis_fsm и redis_url заданы — FSM в Redis; иначе в памяти (удобно без Redis локально).
    """
    if use_redis_fsm and redis_url:
        storage = RedisStorage.from_url(redis_url)
    else:
        storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    dp.message.middleware(LoggingMiddleware())
    dp.callback_query.middleware(LoggingMiddleware())
    dp.message.middleware(ErrorMiddleware(admin_chat_id))
    dp.callback_query.middleware(ErrorMiddleware(admin_chat_id))
    dp.include_router(start.router)
    dp.include_router(tours.router)
    dp.include_router(dates.router)
    dp.include_router(calendar_handlers.router)
    dp.include_router(booking.router)
    dp.include_router(admin.router)
    dp.include_router(fallback.router)  # последним — только сообщения, не попавшие в меню/туры/даты/бронь
    return dp


async def set_commands(bot: Bot) -> None:
    await bot.set_my_commands(BOT_COMMANDS)
    logger.info("Bot commands set")
