"""Управление турами (4.4): список, добавление, редактирование, деактивация."""
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.status import HTTP_302_FOUND

from database.repositories.tours import ToursRepository
from web_admin.deps import admin_redirect, get_db_pool, get_templates

router = APIRouter(prefix="/tours", tags=["admin-tours"])

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "static" / "uploads" / "tours"
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}


async def _save_upload(file: UploadFile) -> str | None:
    """Сохраняет загруженный файл в static/uploads/tours, возвращает путь вида /static/uploads/tours/xxx.ext."""
    if not file or not file.filename:
        return None
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        ext = ".jpg"
    name = f"{uuid.uuid4().hex}{ext}"
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = UPLOAD_DIR / name
    try:
        content = await file.read()
        path.write_bytes(content)
    except Exception:
        return None
    return f"/static/uploads/tours/{name}"


@router.get("", response_class=HTMLResponse)
async def tours_list(
    request: Request,
    templates=Depends(get_templates),
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    repo = ToursRepository(pool)
    tours = await repo.get_all(active_only=False)
    return templates.TemplateResponse(
        "tours/list.html",
        {"request": request, "tours": tours},
    )


@router.get("/add", response_class=HTMLResponse)
async def tour_add_form(
    request: Request,
    templates=Depends(get_templates),
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    return templates.TemplateResponse(
        "tours/form.html",
        {"request": request, "tour": None, "title": "Добавить тур"},
    )


@router.post("/add", response_class=HTMLResponse)
async def tour_add_post(
    request: Request,
    name: str = Form(...),
    description: str = Form(""),
    duration: str = Form(""),
    price: str = Form(""),
    photo: UploadFile = File(None),
    templates=Depends(get_templates),
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    price_int = None
    if price.strip():
        try:
            price_int = int(price.strip())
        except ValueError:
            pass
    photo_path = await _save_upload(photo) if photo and photo.filename else None
    repo = ToursRepository(pool)
    await repo.create(
        name=name.strip(),
        description=description.strip() or None,
        duration=duration.strip() or None,
        price=price_int,
        photo_file_id=photo_path,
    )
    return RedirectResponse(url="/tours", status_code=HTTP_302_FOUND)


@router.get("/{tour_id:int}/edit", response_class=HTMLResponse)
async def tour_edit_form(
    request: Request,
    tour_id: int,
    templates=Depends(get_templates),
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    repo = ToursRepository(pool)
    tour = await repo.get_by_id(tour_id)
    if not tour:
        return RedirectResponse(url="/tours", status_code=HTTP_302_FOUND)
    return templates.TemplateResponse(
        "tours/form.html",
        {"request": request, "tour": tour, "title": "Редактировать тур"},
    )


@router.post("/{tour_id:int}/edit", response_class=HTMLResponse)
async def tour_edit_post(
    request: Request,
    tour_id: int,
    name: str = Form(...),
    description: str = Form(""),
    duration: str = Form(""),
    price: str = Form(""),
    photo: UploadFile = File(None),
    templates=Depends(get_templates),
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    repo = ToursRepository(pool)
    tour = await repo.get_by_id(tour_id)
    if not tour:
        return RedirectResponse(url="/tours", status_code=HTTP_302_FOUND)
    price_int = None
    if price.strip():
        try:
            price_int = int(price.strip())
        except ValueError:
            pass
    photo_path = await _save_upload(photo) if photo and photo.filename else tour.get("photo_file_id")
    await repo.update(
        tour_id,
        name=name.strip(),
        description=description.strip() or None,
        duration=duration.strip() or None,
        price=price_int,
        photo_file_id=photo_path,
    )
    return RedirectResponse(url="/tours", status_code=HTTP_302_FOUND)


@router.post("/{tour_id:int}/deactivate", response_class=HTMLResponse)
async def tour_deactivate(
    request: Request,
    tour_id: int,
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    repo = ToursRepository(pool)
    await repo.update(tour_id, is_active=False)
    return RedirectResponse(url="/tours", status_code=HTTP_302_FOUND)


@router.post("/{tour_id:int}/activate", response_class=HTMLResponse)
async def tour_activate(
    request: Request,
    tour_id: int,
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    repo = ToursRepository(pool)
    await repo.update(tour_id, is_active=True)
    return RedirectResponse(url="/tours", status_code=HTTP_302_FOUND)


@router.post("/{tour_id:int}/delete", response_class=HTMLResponse)
async def tour_delete(
    request: Request,
    tour_id: int,
    pool=Depends(get_db_pool),
):
    """Удаление тура. Каскадно удаляются даты тура и заявки по ним."""
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    repo = ToursRepository(pool)
    await repo.delete(tour_id)
    return RedirectResponse(url="/tours", status_code=HTTP_302_FOUND)
