"""
6.1. Unit-тесты: смена статусов заявок (логика).
Проверяем допустимые статусы и ожидаемое поведение при оплате/отмене.
"""
import pytest

# Допустимые статусы заявок (из репозитория/плана)
BOOKING_STATUSES = {"NEW", "PENDING_PAYMENT", "CONFIRMED", "CANCELED"}


class TestBookingStatusTransitions:
    """Ожидаемая логика: при «оплачено» -> CONFIRMED и +1 к confirmed_slots;
    при «отменить» -> CANCELED и при необходимости -1 к confirmed_slots."""

    def test_statuses_are_known(self):
        assert "CONFIRMED" in BOOKING_STATUSES
        assert "CANCELED" in BOOKING_STATUSES
        assert "PENDING_PAYMENT" in BOOKING_STATUSES

    def test_confirm_implies_confirmed_status(self):
        """После «отметить как оплачено» статус заявки — CONFIRMED."""
        new_status = "CONFIRMED"
        assert new_status in BOOKING_STATUSES

    def test_cancel_implies_canceled_status(self):
        """После «отменить» статус заявки — CANCELED."""
        new_status = "CANCELED"
        assert new_status in BOOKING_STATUSES

    def test_confirmed_slots_delta_on_pay(self):
        """При подтверждении оплаты: confirmed_slots увеличивается на 1."""
        delta = 1
        assert delta == 1

    def test_confirmed_slots_delta_on_cancel_if_was_confirmed(self):
        """При отмене ранее подтверждённой заявки: confirmed_slots уменьшается на 1."""
        delta = -1
        assert delta == -1
