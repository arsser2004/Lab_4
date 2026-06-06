"""
Точка входа FastAPI: маршруты, middleware безопасности и глобальная обработка ошибок.
OpenAPI/Swagger доступен по /api/docs только в режиме development.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.controllers import auth_router, events_router, info_router
from app.core.error_handlers import register_exception_handlers
from app.core.logging_config import setup_logging
from app.middleware.security import SecurityHeadersMiddleware
from app.openapi.schema import build_openapi


@asynccontextmanager
async def lifespan(_: FastAPI):
    setup_logging()
    yield


def _openapi_urls() -> dict[str, str | None]:
    if settings.swagger_enabled:
        return {
            "docs_url": "/api/docs",
            "redoc_url": "/api/redoc",
            "openapi_url": "/api/openapi.json",
        }
    return {"docs_url": None, "redoc_url": None, "openapi_url": None}


app = FastAPI(
    title=settings.api_title,
    description=settings.api_description,
    version=settings.api_version,
    lifespan=lifespan,
    **_openapi_urls(),
)

app.add_middleware(SecurityHeadersMiddleware)
register_exception_handlers(app)


def custom_openapi():
    return build_openapi(app)


if settings.swagger_enabled:
    app.openapi = custom_openapi

app.include_router(info_router)
app.include_router(auth_router)
app.include_router(events_router)
