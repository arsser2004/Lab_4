"""Односторонний хеш строк JWT перед сохранением в таблицу auth_tokens."""

import hashlib
import hmac
import secrets


_HASH_SEPARATOR = "$"


def hash_token(raw_token: str) -> str:
    """
    Односторонний хеш JWT-строки с уникальной солью.
    В БД сохраняется результат целиком (salt$digest).
    """
    salt = secrets.token_hex(32)
    digest = _compute_digest(raw_token, salt)
    return f"{salt}{_HASH_SEPARATOR}{digest}"


def verify_token(raw_token: str, stored_hash: str) -> bool:
    """Сравнивает сырую строку токена с сохранённым хешем."""
    try:
        salt, expected_digest = stored_hash.split(_HASH_SEPARATOR, 1)
    except ValueError:
        return False
    actual_digest = _compute_digest(raw_token, salt)
    return hmac.compare_digest(actual_digest, expected_digest)


def _compute_digest(raw_token: str, salt: str) -> str:
    payload = f"{salt}{raw_token}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
