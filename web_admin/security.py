"""Проверка кода входа администратора."""
import bcrypt


def verify_admin_code(plain_code: str, hashed_code: str) -> bool:
    """
    Сравнивает введённый код с хешем из ADMIN_LOGIN_CODE_HASH.
    Ожидается bcrypt-хеш вида $2b$...
    """
    plain_code = (plain_code or "").strip()
    hashed_code = (hashed_code or "").strip()
    if not plain_code or not hashed_code:
        return False
    try:
        return bcrypt.checkpw(plain_code.encode("utf-8"), hashed_code.encode("utf-8"))
    except Exception:
        return False

