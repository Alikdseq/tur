"""Управление заявками (4.6): список с фильтрами, детали, отметить оплачено, отменить."""
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.status import HTTP_302_FOUND

from database.repositories.bookings import BookingsRepository
from database.repositories.tour_dates import TourDatesRepository
from database.repositories.tours import ToursRepository
from web_admin.deps import admin_redirect, get_db_pool, get_templates

router = APIRouter(prefix="/bookings", tags=["admin-bookings"])
MSK = ZoneInfo("Europe/Moscow")


@router.get("", response_class=HTMLResponse)
async def bookings_list(
    request: Request,
    status: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    templates=Depends(get_templates),
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    # Пустой статус «— Все —» не фильтруем по статусу
    status_filter = (status or "").strip() or None
    df = dt = None
    if date_from and isinstance(date_from, str) and date_from.strip():
        try:
            df = datetime.strptime(date_from.strip()[:10], "%Y-%m-%d").replace(tzinfo=MSK)
        except ValueError:
            pass
    if date_to and isinstance(date_to, str) and date_to.strip():
        try:
            dt = datetime.strptime(date_to.strip()[:10] + " 23:59:59", "%Y-%m-%d %H:%M:%S").replace(tzinfo=MSK)
        except ValueError:
            pass
    repo = BookingsRepository(pool)
    dates_repo = TourDatesRepository(pool)
    tours_repo = ToursRepository(pool)
    bookings = await repo.list_all(status=status_filter, date_from=df, date_to=dt, limit=200)
    tour_ids = {b["tour_id"] for b in bookings}
    date_ids = {b["tour_date_id"] for b in bookings}
    tour_names = {}
    date_starts = {}
    for tid in tour_ids:
        t = await tours_repo.get_by_id(tid)
        tour_names[tid] = t["name"] if t else "—"
    for did in date_ids:
        d = await dates_repo.get_by_id(did)
        date_starts[did] = d["date_start"] if d else None
    for b in bookings:
        b["tour_name"] = tour_names.get(b["tour_id"], "—")
        b["date_start"] = date_starts.get(b["tour_date_id"])
    return templates.TemplateResponse(
        "bookings/list.html",
        {
            "request": request,
            "bookings": bookings,
            "filter_status": status,
            "filter_date_from": date_from or "",
            "filter_date_to": date_to or "",
        },
    )


@router.get("/{booking_id:int}", response_class=HTMLResponse)
async def booking_detail(
    request: Request,
    booking_id: int,
    templates=Depends(get_templates),
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    repo = BookingsRepository(pool)
    dates_repo = TourDatesRepository(pool)
    tours_repo = ToursRepository(pool)
    booking = await repo.get_by_id(booking_id)
    if not booking:
        return RedirectResponse(url="/bookings", status_code=HTTP_302_FOUND)
    tour = await tours_repo.get_by_id(booking["tour_id"])
    date_row = await dates_repo.get_by_id(booking["tour_date_id"])
    return templates.TemplateResponse(
        "bookings/detail.html",
        {
            "request": request,
            "booking": booking,
            "tour_name": tour["name"] if tour else "—",
            "date_start": date_row["date_start"] if date_row else None,
        },
    )


@router.post("/{booking_id:int}/pay", response_class=HTMLResponse)
async def booking_mark_paid(
    request: Request,
    booking_id: int,
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    bookings_repo = BookingsRepository(pool)
    dates_repo = TourDatesRepository(pool)
    booking = await bookings_repo.get_by_id(booking_id)
    if not booking:
        return RedirectResponse(url="/bookings", status_code=HTTP_302_FOUND)
    if booking["status"] == "CONFIRMED":
        return RedirectResponse(url=f"/bookings/{booking_id}", status_code=HTTP_302_FOUND)
    people_count = booking.get("people_count", 1)
    await bookings_repo.update_status(booking_id, "CONFIRMED")
    await dates_repo.increment_confirmed_slots(booking["tour_date_id"], people_count)
    chat_id = booking.get("chat_id")
    if chat_id:
        bot = getattr(request.app.state, "bot", None)
        if bot:
            try:
                await bot.send_message(
                    chat_id,
                    "✅ Ваша бронь подтверждена после оплаты. Хорошей поездки!",
                )
            except Exception:
                pass
    return RedirectResponse(url=f"/bookings/{booking_id}", status_code=HTTP_302_FOUND)


@router.post("/{booking_id:int}/cancel", response_class=HTMLResponse)
async def booking_cancel(
    request: Request,
    booking_id: int,
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    bookings_repo = BookingsRepository(pool)
    dates_repo = TourDatesRepository(pool)
    booking = await bookings_repo.get_by_id(booking_id)
    if not booking:
        return RedirectResponse(url="/bookings", status_code=HTTP_302_FOUND)
    was_confirmed = booking["status"] == "CONFIRMED"
    await bookings_repo.update_status(booking_id, "CANCELED")
    if was_confirmed:
        people_count = booking.get("people_count", 1)
        await dates_repo.increment_confirmed_slots(booking["tour_date_id"], -people_count)
    chat_id = booking.get("chat_id")
    if chat_id:
        bot = getattr(request.app.state, "bot", None)
        if bot:
            try:
                await bot.send_message(
                    chat_id,
                    "К сожалению, ваша заявка была отменена. Если вопрос остаётся актуальным — оформите заявку заново или свяжитесь с нами.",
                )
            except Exception:
                pass
    return RedirectResponse(url=f"/bookings/{booking_id}", status_code=HTTP_302_FOUND)


@router.post("/{booking_id:int}/delete", response_class=HTMLResponse)
async def booking_delete(
    request: Request,
    booking_id: int,
    pool=Depends(get_db_pool),
):
    """Удаление заявки. Если статус CONFIRMED — уменьшаем confirmed_slots у даты."""
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    bookings_repo = BookingsRepository(pool)
    dates_repo = TourDatesRepository(pool)
    booking = await bookings_repo.get_by_id(booking_id)
    if not booking:
        return RedirectResponse(url="/bookings", status_code=HTTP_302_FOUND)
    if booking["status"] == "CONFIRMED":
        people_count = booking.get("people_count", 1)
        await dates_repo.increment_confirmed_slots(booking["tour_date_id"], -people_count)
    await bookings_repo.delete(booking_id)
    return RedirectResponse(url="/bookings", status_code=HTTP_302_FOUND)
