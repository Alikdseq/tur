"""Маршруты веб-панели (модуль 2)."""
from fastapi import APIRouter

from web_admin.routes import auth, bookings, clients, dates, tours

router = APIRouter()
router.include_router(auth.router)
router.include_router(tours.router)
router.include_router(dates.router)
router.include_router(bookings.router)
router.include_router(clients.router)

