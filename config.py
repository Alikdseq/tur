"""
Загрузка конфигурации через pydantic-settings из .env и переменных окружения.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Telegram Bot
    BOT_TOKEN: str = ""
    ADMIN_CHAT_ID: int = 0

    # PostgreSQL
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "app"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = "tours"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def database_url_sync(self) -> str:
        """Для Alembic и синхронных скриптов."""
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # Redis (для FSM; если False — состояния в памяти, удобно для локального теста без Redis)
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    USE_REDIS_FSM: bool = True

    @property
    def redis_url(self) -> str:
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/0"

    # Веб-панель
    ADMIN_LOGIN_CODE_HASH: str = ""

    # Окружение
    BASE_TIMEZONE: str = "Europe/Moscow"
    WEB_APP_URL: str = ""
    WEBHOOK_URL: str = ""

    # Секрет для cookie-сессий веб-панели
    SESSION_SECRET: str = "change-me-session-secret"


def get_settings() -> Settings:
    return Settings()
