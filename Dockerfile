# Multi-stage: сборка зависимостей и рантайм
FROM python:3.12-slim as builder

WORKDIR /build
RUN pip install --no-cache-dir --upgrade pip

COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

# Рантайм-образ
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/*

COPY . .

EXPOSE 8000

# Запуск без отдельного .sh — избегаем проблем с CRLF на Windows
CMD ["sh", "-c", "alembic upgrade head || true && exec uvicorn main:app --host 0.0.0.0 --port 8000"]
