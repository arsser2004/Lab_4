"""Выдача и сброс HttpOnly-cookies с JWT (access и refresh)."""

from datetime import timedelta

from fastapi import Response

from app.config import settings
from app.security.durations import parse_duration

ACCESS_TOKEN_COOKIE = "access_token"
REFRESH_TOKEN_COOKIE = "refresh_token"

_ACCESS_MAX_AGE = int(parse_duration(settings.jwt_access_expiration).total_seconds())
_REFRESH_MAX_AGE = int(parse_duration(settings.jwt_refresh_expiration).total_seconds())


def _cookie_params(max_age: int) -> dict:
    return {
        "httponly": True,
        "secure": settings.cookie_secure,
        "samesite": settings.cookie_samesite,
        "max_age": max_age,
        "path": "/",
    }


def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    """Устанавливает пару HttpOnly-cookies с access и refresh JWT."""
    response.set_cookie(ACCESS_TOKEN_COOKIE, access_token, **_cookie_params(_ACCESS_MAX_AGE))
    response.set_cookie(REFRESH_TOKEN_COOKIE, refresh_token, **_cookie_params(_REFRESH_MAX_AGE))


def clear_auth_cookies(response: Response) -> None:
    """Удаляет cookies авторизации (logout)."""
    params = {
        "httponly": True,
        "secure": settings.cookie_secure,
        "samesite": settings.cookie_samesite,
        "path": "/",
    }
    response.delete_cookie(ACCESS_TOKEN_COOKIE, **params)
    response.delete_cookie(REFRESH_TOKEN_COOKIE, **params)


def access_cookie_max_age() -> timedelta:
    return parse_duration(settings.jwt_access_expiration)
