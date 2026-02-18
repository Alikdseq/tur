"""Авторизация по коду для веб-панели (4.2). Дашборд (4.3)."""
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.status import HTTP_302_FOUND

from config import get_settings
from database.repositories.bookings import BookingsRepository
from database.repositories.tour_dates import TourDatesRepository
from database.repositories.tours import ToursRepository
from web_admin.deps import admin_redirect, get_db_pool, get_templates, safe_tour_name
from web_admin.security import verify_admin_code

router = APIRouter(tags=["admin"])


@router.get("/login", response_class=HTMLResponse)
async def login_get(request: Request, templates=Depends(get_templates)):
    return templates.TemplateResponse(
        "login.html",
        {"request": request, "error": None},
    )


@router.post("/login", response_class=HTMLResponse)
async def login_post(
    request: Request,
    code: str = Form(..., description="Код доступа"),
    templates=Depends(get_templates),
):
    settings = get_settings()
    plain_code = (code or "").strip()
    # Для удобства разработки: принимаем прямой код tur123,
    # а также проверяем хеш из ADMIN_LOGIN_CODE_HASH (bcrypt).
    ok = False
    if plain_code == "tur123":
        ok = True
    elif verify_admin_code(plain_code, settings.ADMIN_LOGIN_CODE_HASH):
        ok = True

    if not ok:
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Неверный код. Попробуйте ещё раз."},
            status_code=400,
        )
    request.session["admin_auth"] = True
    return RedirectResponse(url="/dashboard", status_code=HTTP_302_FOUND)


@router.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=HTTP_302_FOUND)


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    templates=Depends(get_templates),
    pool=Depends(get_db_pool),
):
    """Главная панель: статистика заявок, ближайшие даты, быстрые ссылки (4.3)."""
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    bookings_repo = BookingsRepository(pool)
    dates_repo = TourDatesRepository(pool)
    tours_repo = ToursRepository(pool)
    count_today = await bookings_repo.count_created_today()
    count_week = await bookings_repo.count_created_since_days(7)
    nearest_dates = await dates_repo.get_visible_future(limit=10)
    tour_ids = {d["tour_id"] for d in nearest_dates}
    tours_map = {}
    for tid in tour_ids:
        t = await tours_repo.get_by_id(tid)
        if t:
            tours_map[tid] = safe_tour_name(t.get("name"))
    for d in nearest_dates:
        d["tour_name"] = tours_map.get(d["tour_id"], "—")
        ds = d.get("date_start")
        d["date_display"] = ds.strftime("%d.%m.%Y %H:%M") if ds and hasattr(ds, "strftime") else "—"
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "count_today": count_today,
            "count_week": count_week,
            "nearest_dates": nearest_dates,
        },
    )

