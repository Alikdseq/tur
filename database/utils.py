"""
Вспомогательные функции для работы с данными БД.
Используются в боте/веб-панели и покрываются unit-тестами (6.1).
"""


def free_slots(total_slots: int, confirmed_slots: int) -> int:
    """Число свободных мест на дату: total_slots - confirmed_slots."""
    return total_slots - confirmed_slots


def has_free_slots(total_slots: int, confirmed_slots: int) -> bool:
    """Есть ли хотя бы одно свободное место."""
    return free_slots(total_slots, confirmed_slots) > 0
