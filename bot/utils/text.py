"""Утилиты для текста: безопасное отображение названий из БД (кириллица/латиница)."""


def safe_tour_name(name: str | None) -> str:
    """Название тура для отображения в боте. При битой кодировке или некириллице — подставка."""
    if not name or not isinstance(name, str):
        return "Тур"
    cyr = "абвгдеёжзийклмнопрстуфхцчшщъыьэюяАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
    lat = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,—-"
    allowed = set(cyr + lat)
    other = sum(1 for c in name if c not in allowed)
    if other > len(name) // 2 or not name.strip():
        return "Название тура"
    return name.strip()
