"""Общие зависимости и утилиты для веб-панели."""
from fastapi import Depends, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.status import HTTP_302_FOUND

from database.pool import get_pool


def safe_tour_name(name: str | None) -> str:
    """Корректное отображение названия тура: при битой кодировке или некириллических символах — подставка."""
    if not name or not isinstance(name, str):
        return "—"
    # Допустимы: кириллица, латиница, цифры, пробел, точка, запятая, дефис
    cyr = "абвгдеёжзийклмнопрстуфхцчшщъыьэюяАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
    lat = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,—-"
    allowed = set(cyr + lat)
    other = sum(1 for c in name if c not in allowed)
    if other > len(name) // 2 or (len(name.strip()) == 0):
        return "Название тура"
    return name.strip()

templates = Jinja2Templates(directory="web_admin/templates")


def get_templates() -> Jinja2Templates:
    return templates


def get_db_pool():
    """Пул БД для использования в роутах."""
    return get_pool()


def admin_redirect(request: Request):
    """Если не авторизован — редирект на /login. Иначе None."""
    if not request.session.get("admin_auth"):
        return RedirectResponse(url="/login", status_code=HTTP_302_FOUND)
    return None

