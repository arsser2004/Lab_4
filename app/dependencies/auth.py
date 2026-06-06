"""
Зависимости FastAPI для защищённых маршрутов.
Извлекает access JWT из HttpOnly-cookie и проверяет сессию в БД.
"""

from fastapi import Depends, Request, Security
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.database import get_db
from app.exceptions import UnauthorizedError
from app.models.user import User
from app.security.cookies import ACCESS_TOKEN_COOKIE, REFRESH_TOKEN_COOKIE
from app.services.auth_service import AuthService

access_cookie_security = APIKeyCookie(
    name=ACCESS_TOKEN_COOKIE,
    scheme_name="CookieAuth",
    auto_error=False,
    description="HttpOnly access_token (JWT)",
)
refresh_cookie_security = APIKeyCookie(
    name=REFRESH_TOKEN_COOKIE,
    scheme_name="RefreshCookieAuth",
    auto_error=False,
    description="HttpOnly refresh_token (JWT)",
)


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db)


def get_current_user(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
) -> User:
    """
    Guard: извлекает access JWT из HttpOnly-cookie, проверяет подпись,
    срок действия и наличие неотозванной записи в БД.
    """
    access_token = request.cookies.get(ACCESS_TOKEN_COOKIE)
    if not access_token:
        raise UnauthorizedError("Authentication required")
    return auth_service.authenticate_access_token(access_token)


def require_cookie_auth(
    _: str | None = Security(access_cookie_security),
    current_user: User = Depends(get_current_user),
) -> User:
    """Маркер OpenAPI: эндпоинт требует cookie access_token."""
    return current_user
