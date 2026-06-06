"""Сборка OpenAPI-схемы: метаданные, securitySchemes, теги."""

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from app.config import settings
from app.security.cookies import ACCESS_TOKEN_COOKIE, REFRESH_TOKEN_COOKIE


def build_openapi(app: FastAPI) -> dict:
    if app.openapi_schema:
        return app.openapi_schema

    schema = get_openapi(
        title=settings.api_title,
        version=settings.api_version,
        description=settings.api_description,
        routes=app.routes,
    )

    schema["tags"] = [
        {
            "name": "Info",
            "description": "Публичный эндпоинт из Lab_1 — дни до Нового года.",
        },
        {
            "name": "Auth",
            "description": (
                "Регистрация, вход, JWT в HttpOnly cookies, OAuth Yandex ID, сброс пароля."
            ),
        },
        {
            "name": "Events",
            "description": "CRUD событий обратного отсчёта (Lab_2). Доступ только владельцу записи.",
        },
    ]

    schema.setdefault("components", {}).setdefault("securitySchemes", {})
    schema["components"]["securitySchemes"].update(
        {
            "CookieAuth": {
                "type": "apiKey",
                "in": "cookie",
                "name": ACCESS_TOKEN_COOKIE,
                "description": (
                    "Access JWT в HttpOnly cookie. Устанавливается после POST /auth/login "
                    "или /auth/register. Swagger UI на том же origin отправляет cookie автоматически."
                ),
            },
            "RefreshCookieAuth": {
                "type": "apiKey",
                "in": "cookie",
                "name": REFRESH_TOKEN_COOKIE,
                "description": "Refresh JWT в HttpOnly cookie. Используется для POST /auth/refresh.",
            },
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
                "description": (
                    "Документационная схема Bearer. В production токены передаются только через cookies."
                ),
            },
            "OAuth2Yandex": {
                "type": "oauth2",
                "description": "Authorization Code Grant через Yandex ID (реализован вручную в Lab_3).",
                "flows": {
                    "authorizationCode": {
                        "authorizationUrl": "https://oauth.yandex.ru/authorize",
                        "tokenUrl": "https://oauth.yandex.ru/token",
                        "scopes": {
                            "login:info": "Логин, имя, пол",
                            "login:email": "Адрес электронной почты",
                        },
                    }
                },
            },
        }
    )

    app.openapi_schema = schema
    return schema
