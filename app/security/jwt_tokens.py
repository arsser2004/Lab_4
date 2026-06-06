"""
Создание и проверка access/refresh JWT.
В payload: sub (user id), jti (id записи в auth_tokens), type, exp.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from app.config import Settings, settings
from app.exceptions import UnauthorizedError
from app.security.durations import parse_duration

_TOKEN_TYPE_ACCESS = "access"
_TOKEN_TYPE_REFRESH = "refresh"


class JwtTokenService:
    """Генерация и проверка access/refresh JWT (секреты из конфигурации)."""

    def __init__(self, app_settings: Settings | None = None) -> None:
        self._settings = app_settings or settings
        self._access_ttl = parse_duration(self._settings.jwt_access_expiration)
        self._refresh_ttl = parse_duration(self._settings.jwt_refresh_expiration)

    def create_access_token(
        self,
        user_id: uuid.UUID,
        *,
        token_id: uuid.UUID | None = None,
    ) -> tuple[str, datetime, uuid.UUID]:
        return self._create_token(user_id, _TOKEN_TYPE_ACCESS, self._access_ttl, token_id)

    def create_refresh_token(
        self,
        user_id: uuid.UUID,
        *,
        token_id: uuid.UUID | None = None,
    ) -> tuple[str, datetime, uuid.UUID]:
        return self._create_token(user_id, _TOKEN_TYPE_REFRESH, self._refresh_ttl, token_id)

    def decode_access_token(self, token: str) -> dict[str, Any]:
        return self._decode_token(token, _TOKEN_TYPE_ACCESS, self._settings.jwt_access_secret)

    def decode_refresh_token(self, token: str) -> dict[str, Any]:
        return self._decode_token(token, _TOKEN_TYPE_REFRESH, self._settings.jwt_refresh_secret)

    def _create_token(
        self,
        user_id: uuid.UUID,
        token_type: str,
        ttl: timedelta,
        token_id: uuid.UUID | None,
    ) -> tuple[str, datetime, uuid.UUID]:
        now = datetime.now(UTC)
        expires_at = now + ttl
        session_id = token_id or uuid.uuid4()
        secret = (
            self._settings.jwt_access_secret
            if token_type == _TOKEN_TYPE_ACCESS
            else self._settings.jwt_refresh_secret
        )
        payload = {
            "sub": str(user_id),
            "jti": str(session_id),
            "type": token_type,
            "iat": int(now.timestamp()),
            "exp": int(expires_at.timestamp()),
        }
        encoded = jwt.encode(payload, secret, algorithm="HS256")
        return encoded, expires_at, session_id

    def _decode_token(self, token: str, expected_type: str, secret: str) -> dict[str, Any]:
        try:
            payload = jwt.decode(
                token,
                secret,
                algorithms=["HS256"],
                options={"require": ["sub", "jti", "exp", "iat", "type"]},
            )
        except jwt.PyJWTError as exc:
            raise UnauthorizedError("Invalid or expired token") from exc

        if payload.get("type") != expected_type:
            raise UnauthorizedError("Invalid token type")

        return payload


jwt_token_service = JwtTokenService()
