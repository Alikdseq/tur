#!/bin/sh
set -e
cd /app
# Миграции: при первом запуске выполни вручную: docker-compose exec app alembic upgrade head
alembic upgrade head || true
exec uvicorn main:app --host 0.0.0.0 --port 8000
