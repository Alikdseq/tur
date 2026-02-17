# Туры Снежаны — бот и веб-панель

Система бронирования туров: Telegram-бот (модуль 1) и веб-панель управления (модуль 2).

## Структура проекта

```
project/
├── bot/               # Модуль 1 — Telegram-бот
│   ├── handlers/
│   ├── keyboards/
│   ├── middlewares/
│   ├── services/
│   └── utils/
├── web_admin/         # Модуль 2 — веб-панель
│   ├── routes/
│   ├── templates/
│   └── static/
├── database/          # Модели БД и репозитории
├── docker/
├── tests/
├── .env.example
├── docker-compose.yml
└── README.md
```

## Запуск (после настройки)

1. Скопировать `.env.example` в `.env` и заполнить переменные.
2. `docker-compose up -d`
3. Применить миграции БД (команда будет добавлена).

## Технологии

- Python 3.11+, aiogram 3.x, FastAPI
- PostgreSQL, Redis
- Docker, Nginx
