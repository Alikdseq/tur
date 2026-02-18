"""Управление датами туров (4.5): список, добавление, редактирование, скрытие, архивирование."""
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.status import HTTP_302_FOUND

from database.repositories.tour_dates import TourDatesRepository
from database.repositories.tours import ToursRepository
from web_admin.deps import admin_redirect, get_db_pool, get_templates, safe_tour_name

router = APIRouter(prefix="/dates", tags=["admin-dates"])
MSK = ZoneInfo("Europe/Moscow")


def _free_slots(row: dict) -> int:
    return row["total_slots"] - row["confirmed_slots"]


def _row_class(row: dict) -> str:
    free = _free_slots(row)
    if free <= 0:
        return "table-danger"
    if free <= 2:
        return "table-warning"
    return ""


@router.get("", response_class=HTMLResponse)
async def dates_list(
    request: Request,
    templates=Depends(get_templates),
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    dates_repo = TourDatesRepository(pool)
    tours_repo = ToursRepository(pool)
    dates = await dates_repo.get_all_ordered(limit=200, future_first=True)
    tours_map = {}
    for d in dates:
        if d["tour_id"] not in tours_map:
            t = await tours_repo.get_by_id(d["tour_id"])
            tours_map[d["tour_id"]] = safe_tour_name(t["name"] if t else None)
    for d in dates:
        d["tour_name"] = tours_map[d["tour_id"]]
        d["free_slots"] = _free_slots(d)
        d["row_class"] = _row_class(d)
    return templates.TemplateResponse(
        "dates/list.html",
        {"request": request, "dates": dates},
    )


@router.get("/add", response_class=HTMLResponse)
async def date_add_form(
    request: Request,
    templates=Depends(get_templates),
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    tours_repo = ToursRepository(pool)
    tours = await tours_repo.get_all(active_only=True)
    return templates.TemplateResponse(
        "dates/form.html",
        {"request": request, "date_row": None, "date_start_local": None, "tours": tours, "title": "Добавить дату"},
    )


@router.post("/add", response_class=HTMLResponse)
async def date_add_post(
    request: Request,
    tour_id: int = Form(...),
    date_start: str = Form(...),
    total_slots: int = Form(...),
    is_visible: str = Form("1"),
    templates=Depends(get_templates),
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    try:
        dt = datetime.fromisoformat(date_start.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=MSK)
    except (ValueError, TypeError):
        return RedirectResponse(url="/dates/add", status_code=HTTP_302_FOUND)
    repo = TourDatesRepository(pool)
    await repo.create(
        tour_id=tour_id,
        date_start=dt,
        total_slots=total_slots,
        is_visible=(is_visible == "1"),
    )
    return RedirectResponse(url="/dates", status_code=HTTP_302_FOUND)


@router.get("/{date_id:int}/edit", response_class=HTMLResponse)
async def date_edit_form(
    request: Request,
    date_id: int,
    templates=Depends(get_templates),
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    dates_repo = TourDatesRepository(pool)
    tours_repo = ToursRepository(pool)
    date_row = await dates_repo.get_by_id(date_id)
    if not date_row:
        return RedirectResponse(url="/dates", status_code=HTTP_302_FOUND)
    tours = await tours_repo.get_all(active_only=False)
    ds = date_row.get("date_start")
    date_start_local = None
    if ds:
        if hasattr(ds, "astimezone"):
            ds = ds.astimezone(MSK)
        date_start_local = ds.strftime("%Y-%m-%dT%H:%M")
    return templates.TemplateResponse(
        "dates/form.html",
        {"request": request, "date_row": date_row, "date_start_local": date_start_local, "tours": tours, "title": "Редактировать дату"},
    )


@router.post("/{date_id:int}/edit", response_class=HTMLResponse)
async def date_edit_post(
    request: Request,
    date_id: int,
    tour_id: int = Form(...),
    date_start: str = Form(...),
    total_slots: int = Form(...),
    is_visible: str = Form("1"),
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    dates_repo = TourDatesRepository(pool)
    date_row = await dates_repo.get_by_id(date_id)
    if not date_row:
        return RedirectResponse(url="/dates", status_code=HTTP_302_FOUND)
    try:
        dt = datetime.fromisoformat(date_start.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=MSK)
    except (ValueError, TypeError):
        return RedirectResponse(url=f"/dates/{date_id}/edit", status_code=HTTP_302_FOUND)
    await dates_repo.update(
        date_id,
        date_start=dt,
        total_slots=total_slots,
        is_visible=(is_visible == "1"),
    )
    return RedirectResponse(url="/dates", status_code=HTTP_302_FOUND)


@router.post("/{date_id:int}/hide", response_class=HTMLResponse)
async def date_hide(
    request: Request,
    date_id: int,
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    repo = TourDatesRepository(pool)
    await repo.update(date_id, is_visible=False)
    return RedirectResponse(url="/dates", status_code=HTTP_302_FOUND)


@router.post("/{date_id:int}/show", response_class=HTMLResponse)
async def date_show(
    request: Request,
    date_id: int,
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    repo = TourDatesRepository(pool)
    await repo.update(date_id, is_visible=True)
    return RedirectResponse(url="/dates", status_code=HTTP_302_FOUND)


@router.post("/{date_id:int}/archive", response_class=HTMLResponse)
async def date_archive(
    request: Request,
    date_id: int,
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    repo = TourDatesRepository(pool)
    await repo.update(date_id, is_archived=True)
    return RedirectResponse(url="/dates", status_code=HTTP_302_FOUND)


@router.post("/{date_id:int}/delete", response_class=HTMLResponse)
async def date_delete(
    request: Request,
    date_id: int,
    pool=Depends(get_db_pool),
):
    """Удаление даты тура. Заявки по этой дате удаляются каскадно."""
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    repo = TourDatesRepository(pool)
    await repo.delete(date_id)
    return RedirectResponse(url="/dates", status_code=HTTP_302_FOUND)
