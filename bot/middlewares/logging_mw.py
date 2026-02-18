"""Middleware: логирование входящих апдейтов."""
import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if isinstance(event, Update):
            update_id = event.update_id
            kind = "message" if event.message else "callback" if event.callback_query else "other"
            logger.info("Update %s (%s)", update_id, kind)
        return await handler(event, data)
