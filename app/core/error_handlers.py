"""
Глобальные обработчики исключений: клиенту — безопасные сообщения,
внутренние ошибки — только в логах сервера.
"""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.exceptions import AppError

logger = logging.getLogger(__name__)


def _public_validation_errors(errors: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Убирает input/ctx из ответа клиенту (могут содержать пароль)."""
    public: list[dict[str, str]] = []
    for err in errors:
        loc = err.get("loc", ())
        field_parts = [str(part) for part in loc if part not in {"body", "query", "path"}]
        public.append(
            {
                "field": ".".join(field_parts) if field_parts else "request",
                "message": str(err.get("msg", "Invalid value")),
            }
        )
    return public


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        if exc.status_code >= 500:
            logger.error("Application error: %s", exc.message)
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    @app.exception_handler(RequestValidationError)
    async def request_validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = _public_validation_errors(exc.errors())
        logger.info("Validation failed: %s", errors)
        return JSONResponse(
            status_code=400,
            content={"detail": "Validation failed", "errors": errors},
        )

    @app.exception_handler(ValidationError)
    async def pydantic_validation_handler(_: Request, exc: ValidationError) -> JSONResponse:
        errors = _public_validation_errors(exc.errors())
        return JSONResponse(
            status_code=400,
            content={"detail": "Validation failed", "errors": errors},
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else "Request failed"
        return JSONResponse(status_code=exc.status_code, content={"detail": detail})

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )
