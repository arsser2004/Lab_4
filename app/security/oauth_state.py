"""Генерация и проверка параметра state для защиты OAuth от CSRF."""

import secrets

from fastapi import Response

from app.config import settings

OAUTH_STATE_COOKIE = "oauth_state"
_OAUTH_STATE_MAX_AGE = 600


def generate_oauth_state() -> str:
    """CSRF-токен для OAuth: сохраняется в HttpOnly-cookie и сверяется в callback."""
    return secrets.token_urlsafe(32)


def set_oauth_state_cookie(response: Response, state: str) -> None:
    response.set_cookie(
        OAUTH_STATE_COOKIE,
        state,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=_OAUTH_STATE_MAX_AGE,
        path="/",
    )


def clear_oauth_state_cookie(response: Response) -> None:
    response.delete_cookie(
        OAUTH_STATE_COOKIE,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )


def is_valid_oauth_state(cookie_value: str | None, query_state: str | None) -> bool:
    if not cookie_value or not query_state:
        return False
    return secrets.compare_digest(cookie_value, query_state)
