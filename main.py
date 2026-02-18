"""
Точка входа: FastAPI (веб-панель + вебхук бота).
Если WEBHOOK_URL не задан — бот получает апдейты через long polling (чтобы бот реагировал и без публичного URL).
"""
import asyncio
import logging

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from aiogram.types import Update

from config import get_settings
from database.pool import init_pool, close_pool, get_pool
from bot.app import create_bot, create_dispatcher, set_commands
from web_admin import router as admin_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
_polling_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _polling_task
    try:
        await init_pool(settings.database_url_sync)
        logger.info("Database pool initialized")
    except Exception as e:
        logger.error(
            "PostgreSQL недоступен (хост=%s, порт=%s). "
            "Для запуска на ПК: в .env укажите POSTGRES_HOST=localhost, POSTGRES_PORT=5432 (или ваш порт), "
            "запустите PostgreSQL и создайте БД. Ошибка: %s",
            settings.POSTGRES_HOST,
            settings.POSTGRES_PORT,
            e,
        )
        raise

    # Бот и диспетчер (пул БД в workflow_data для хендлеров)
    bot = create_bot(settings.BOT_TOKEN)
    dp = create_dispatcher(
        admin_chat_id=settings.ADMIN_CHAT_ID or 0,
        redis_url=settings.redis_url,
        use_redis_fsm=settings.USE_REDIS_FSM,
    )
    dp["pool"] = get_pool()
    app.state.bot = bot
    app.state.dp = dp
    if settings.BOT_TOKEN:
        try:
            await set_commands(bot)
        except Exception as e:
            logger.warning("Could not set bot commands: %s", e)

    if settings.WEBHOOK_URL:
        try:
            await bot.set_webhook(settings.WEBHOOK_URL)
            logger.info("Webhook set: %s", settings.WEBHOOK_URL)
        except Exception as e:
            logger.warning("Could not set webhook: %s", e)
    else:
        # Без webhook — получаем апдейты через long polling, чтобы бот реагировал на команды
        try:
            _polling_task = asyncio.create_task(dp.start_polling(bot))
            logger.info("Bot polling started (no WEBHOOK_URL)")
        except Exception as e:
            logger.warning("Could not start polling: %s", e)

    yield

    # Shutdown
    if _polling_task and not _polling_task.done():
        try:
            dp.stop_polling()
            await asyncio.wait_for(_polling_task, timeout=5.0)
        except (asyncio.CancelledError, asyncio.TimeoutError):
            _polling_task.cancel()
        _polling_task = None
    if settings.WEBHOOK_URL:
        try:
            await bot.delete_webhook()
            logger.info("Webhook removed")
        except Exception as e:
            logger.warning("Could not delete webhook: %s", e)
    await bot.session.close()
    await close_pool()
    logger.info("Shutdown complete")


app = FastAPI(title="Туры Снежаны", lifespan=lifespan)

# Сессии для веб-панели (авторизация по коду)
app.add_middleware(SessionMiddleware, secret_key=settings.SESSION_SECRET, session_cookie="snj_admin")

# Статика и маршруты веб-панели
app.mount("/static", StaticFiles(directory="web_admin/static"), name="static")
app.include_router(admin_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/webhook")
async def webhook(request: Request) -> Response:
    """Приём апдейтов от Telegram и передача в Dispatcher."""
    bot = request.app.state.bot
    dp = request.app.state.dp
    try:
        body = await request.json()
        update = Update.model_validate(body)
        await dp.feed_webhook_update(bot, update)
    except Exception as e:
        logger.exception("Webhook error: %s", e)
        return Response(status_code=200)
    return Response(status_code=200)
