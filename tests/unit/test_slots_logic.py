"""
6.1. Unit-тесты: логика подсчёта свободных мест.
"""
import pytest

from database.utils import free_slots, has_free_slots


class TestFreeSlots:
    """Подсчёт свободных мест: free_slots = total_slots - confirmed_slots."""

    def test_free_slots_basic(self):
        assert free_slots(10, 3) == 7
        assert free_slots(5, 0) == 5
        assert free_slots(1, 1) == 0

    def test_free_slots_zero_total(self):
        assert free_slots(0, 0) == 0

    def test_free_slots_all_confirmed(self):
        assert free_slots(10, 10) == 0

    def test_free_slots_large(self):
        assert free_slots(1000, 234) == 766


class TestHasFreeSlots:
    """Проверка наличия свободных мест."""

    def test_has_free_when_some(self):
        assert has_free_slots(10, 3) is True
        assert has_free_slots(1, 0) is True

    def test_no_free_when_full(self):
        assert has_free_slots(5, 5) is False
        assert has_free_slots(0, 0) is False

    def test_no_free_when_overbooked(self):
        # Если по ошибке confirmed > total, free_slots отрицательное — мест нет
        assert has_free_slots(3, 5) is False
