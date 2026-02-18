"""Middleware: перехват ошибок, ответ пользователю и уведомление админу."""
import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware, Bot
from aiogram.types import Message, TelegramObject

logger = logging.getLogger(__name__)

ERROR_MESSAGE = "Произошла ошибка. Попробуйте позже или напишите нам в контакты."


class ErrorMiddleware(BaseMiddleware):
    def __init__(self, admin_chat_id: int):
        self.admin_chat_id = admin_chat_id

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        try:
            return await handler(event, data)
        except Exception as e:
            logger.exception("Handler error: %s", e)
            bot: Bot = data.get("bot")
            chat_id = None
            if hasattr(event, "message") and event.message and hasattr(event.message, "chat"):
                chat_id = event.message.chat.id
            elif hasattr(event, "callback_query") and event.callback_query:
                chat_id = event.callback_query.message.chat.id if event.callback_query.message else None
            if chat_id and bot:
                try:
                    await bot.send_message(chat_id, ERROR_MESSAGE)
                except Exception:
                    logger.exception("Failed to send error message to user")
            if self.admin_chat_id and bot:
                try:
                    await bot.send_message(
                        self.admin_chat_id,
                        f"Ошибка в боте: {type(e).__name__}: {e}",
                    )
                except Exception:
                    logger.exception("Failed to notify admin")
            raise
