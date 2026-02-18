"""Клиентская база (4.7): список клиентов из users."""
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.status import HTTP_302_FOUND

from database.repositories.users import UsersRepository
from web_admin.deps import admin_redirect, get_db_pool, get_templates

router = APIRouter(prefix="/clients", tags=["admin-clients"])


@router.get("", response_class=HTMLResponse)
async def clients_list(
    request: Request,
    templates=Depends(get_templates),
    pool=Depends(get_db_pool),
):
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    repo = UsersRepository(pool)
    clients = await repo.list_all(limit=500)
    return templates.TemplateResponse(
        "clients/list.html",
        {"request": request, "clients": clients},
    )


@router.post("/{chat_id:int}/delete", response_class=HTMLResponse)
async def client_delete(
    request: Request,
    chat_id: int,
    pool=Depends(get_db_pool),
):
    """Удаление клиента из таблицы users."""
    redirect = admin_redirect(request)
    if redirect is not None:
        return redirect
    repo = UsersRepository(pool)
    await repo.delete(chat_id)
    return RedirectResponse(url="/clients", status_code=HTTP_302_FOUND)
