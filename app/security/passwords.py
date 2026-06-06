"""Хеширование паролей bcrypt с отдельной солью на каждого пользователя."""

import secrets

import bcrypt


def hash_password(password: str) -> tuple[str, str]:
    """
    Хеширует пароль с уникальной солью.
    Возвращает (password_hash, salt) для сохранения в БД.
    """
    salt = secrets.token_hex(32)
    digest = bcrypt.hashpw(_password_bytes(password, salt), bcrypt.gensalt())
    return digest.decode("utf-8"), salt


def verify_password(password: str, password_hash: str, salt: str) -> bool:
    """Проверяет пароль против сохранённых hash и salt."""
    try:
        return bcrypt.checkpw(
            _password_bytes(password, salt),
            password_hash.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False


def _password_bytes(password: str, salt: str) -> bytes:
    return f"{password}{salt}".encode("utf-8")
