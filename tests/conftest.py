"""
Фикстуры для тестов. Репозитории требуют PostgreSQL (переменные из .env или TEST_*).
"""
import asyncio
import os

import asyncpg
import pytest

# Для интеграционных тестов с БД нужен DSN (postgresql://...)
def _get_test_dsn() -> str | None:
    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        return url
    user = os.environ.get("POSTGRES_USER", "app")
    password = os.environ.get("POSTGRES_PASSWORD", "")
    host = os.environ.get("POSTGRES_HOST", "localhost")
    port = os.environ.get("POSTGRES_PORT", "5432")
    db = os.environ.get("POSTGRES_DB", "tours")
    if not host or host == "postgres":
        return None
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def pool():
    """Пул БД для интеграционных тестов. Если БД недоступна — тесты с pool пропускаются."""
    dsn = _get_test_dsn()
    if not dsn:
        pytest.skip("TEST_DATABASE_URL or POSTGRES_* not set for repo tests")
    try:
        p = await asyncpg.create_pool(dsn, min_size=1, max_size=3, command_timeout=5)
        yield p
        await p.close()
    except Exception as e:
        pytest.skip(f"Could not connect to test DB: {e}")
