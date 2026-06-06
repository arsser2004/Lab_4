"""
Бизнес-логика аутентификации: регистрация, вход, JWT-сессии, OAuth-пользователи,
сброс пароля. Секреты и токены в ответах API не возвращаются.
"""

import secrets
import uuid
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.exceptions import BadRequestError, ConflictError, NotFoundError, UnauthorizedError
from app.models.auth_token import AuthToken, TokenType
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserProfileResponse,
)
from app.security import hash_password, hash_token, jwt_token_service, verify_password, verify_token
from app.security.durations import parse_duration

FORGOT_PASSWORD_MESSAGE = (
    "If an account with this email exists, password reset instructions have been sent"
)


class AuthService:
    """Операции с пользователями и сессиями (хеши паролей и токенов — только в БД)."""

    def __init__(self, db: Session):
        self.db = db

    def register(self, data: RegisterRequest) -> User:
        existing = self.db.scalar(select(User).where(User.email == data.email, User.deleted_at.is_(None)))
        if existing is not None:
            raise ConflictError("User with this email already exists")

        if data.phone:
            phone_taken = self.db.scalar(
                select(User).where(User.phone == data.phone, User.deleted_at.is_(None))
            )
            if phone_taken is not None:
                raise ConflictError("User with this phone already exists")

        password_hash, salt = hash_password(data.password)
        user = User(email=data.email, phone=data.phone, password_hash=password_hash, salt=salt)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def login(self, data: LoginRequest) -> User:
        user = self._get_user_by_email(data.email)
        if user.password_hash is None or user.salt is None:
            raise UnauthorizedError("Invalid email or password")
        if not verify_password(data.password, user.password_hash, user.salt):
            raise UnauthorizedError("Invalid email or password")
        return user

    def issue_token_pair(self, user_id: uuid.UUID) -> tuple[str, str]:
        access_jwt, access_exp, access_id = jwt_token_service.create_access_token(user_id)
        refresh_jwt, refresh_exp, refresh_id = jwt_token_service.create_refresh_token(user_id)

        self._persist_token(access_id, user_id, TokenType.ACCESS, access_jwt, access_exp)
        self._persist_token(refresh_id, user_id, TokenType.REFRESH, refresh_jwt, refresh_exp)
        self.db.commit()
        return access_jwt, refresh_jwt

    def refresh_session(self, refresh_jwt: str) -> tuple[str, str, User]:
        payload = jwt_token_service.decode_refresh_token(refresh_jwt)
        token_id = uuid.UUID(payload["jti"])
        user_id = uuid.UUID(payload["sub"])

        record = self._get_active_token(token_id, TokenType.REFRESH)
        if record.user_id != user_id:
            raise UnauthorizedError("Invalid or expired token")
        if not verify_token(refresh_jwt, record.token_hash):
            raise UnauthorizedError("Invalid or expired token")

        self._revoke_token(record)
        user = self._get_active_user(user_id)
        access_jwt, refresh_jwt = self.issue_token_pair(user.id)
        return access_jwt, refresh_jwt, user

    def authenticate_access_token(self, access_jwt: str) -> User:
        payload = jwt_token_service.decode_access_token(access_jwt)
        token_id = uuid.UUID(payload["jti"])
        user_id = uuid.UUID(payload["sub"])

        record = self._get_active_token(token_id, TokenType.ACCESS)
        if record.user_id != user_id:
            raise UnauthorizedError("Invalid or expired token")
        if not verify_token(access_jwt, record.token_hash):
            raise UnauthorizedError("Invalid or expired token")

        return self._get_active_user(user_id)

    def logout(self, access_jwt: str | None, refresh_jwt: str | None) -> None:
        for raw, token_type in (
            (access_jwt, TokenType.ACCESS),
            (refresh_jwt, TokenType.REFRESH),
        ):
            if not raw:
                continue
            try:
                payload = (
                    jwt_token_service.decode_access_token(raw)
                    if token_type == TokenType.ACCESS
                    else jwt_token_service.decode_refresh_token(raw)
                )
                record = self._get_token(uuid.UUID(payload["jti"]), token_type)
                if record and verify_token(raw, record.token_hash):
                    self._revoke_token(record)
            except UnauthorizedError:
                continue
        self.db.commit()

    def logout_all(self, user_id: uuid.UUID) -> None:
        self.db.execute(
            update(AuthToken)
            .where(
                AuthToken.user_id == user_id,
                AuthToken.revoked.is_(False),
            )
            .values(revoked=True)
        )
        self.db.commit()

    def request_password_reset(self, data: ForgotPasswordRequest) -> str | None:
        """
        Создаёт токен сброса для пользователя с email.
        Возвращает сырой токен только если включён password_reset_expose_token.
        """
        user = self.db.scalar(
            select(User).where(User.email == data.email, User.deleted_at.is_(None))
        )
        if user is None:
            return None

        self.db.execute(
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user.id,
                PasswordResetToken.used.is_(False),
            )
            .values(used=True)
        )

        raw_token = secrets.token_urlsafe(32)
        expires_at = datetime.now(UTC) + parse_duration(settings.password_reset_expiration)
        self.db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=expires_at,
                used=False,
            )
        )
        self.db.commit()

        if settings.password_reset_expose_token:
            return raw_token
        return None

    def reset_password(self, data: ResetPasswordRequest) -> User:
        user = self.db.scalar(
            select(User).where(User.email == data.email, User.deleted_at.is_(None))
        )
        if user is None:
            raise BadRequestError("Invalid reset token or email")

        reset_records = self.db.scalars(
            select(PasswordResetToken).where(
                PasswordResetToken.user_id == user.id,
                PasswordResetToken.used.is_(False),
                PasswordResetToken.expires_at > datetime.now(UTC),
            )
        ).all()

        matched: PasswordResetToken | None = None
        for record in reset_records:
            if verify_token(data.reset_token, record.token_hash):
                matched = record
                break

        if matched is None:
            raise BadRequestError("Invalid reset token or email")

        matched.used = True
        password_hash, salt = hash_password(data.new_password)
        user.password_hash = password_hash
        user.salt = salt
        self.db.add(matched)
        self.db.add(user)
        self.logout_all(user.id)
        return user

    def find_or_create_yandex_user(self, yandex_id: str, email: str | None) -> User:
        user = self.db.scalar(
            select(User).where(User.yandex_id == yandex_id, User.deleted_at.is_(None))
        )
        if user is not None:
            if email and user.email is None:
                user.email = email
                self.db.commit()
                self.db.refresh(user)
            return user

        if email:
            by_email = self.db.scalar(
                select(User).where(User.email == email, User.deleted_at.is_(None))
            )
            if by_email is not None:
                if by_email.yandex_id is not None and by_email.yandex_id != yandex_id:
                    raise ConflictError("Email is already linked to another account")
                by_email.yandex_id = yandex_id
                self.db.commit()
                self.db.refresh(by_email)
                return by_email

        user = User(yandex_id=yandex_id, email=email)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def to_profile(self, user: User) -> UserProfileResponse:
        return UserProfileResponse.from_user(user)

    def _persist_token(
        self,
        token_id: uuid.UUID,
        user_id: uuid.UUID,
        token_type: TokenType,
        raw_jwt: str,
        expires_at: datetime,
    ) -> None:
        self.db.add(
            AuthToken(
                id=token_id,
                user_id=user_id,
                token_type=token_type,
                token_hash=hash_token(raw_jwt),
                expires_at=expires_at,
                revoked=False,
            )
        )

    def _get_active_token(self, token_id: uuid.UUID, token_type: TokenType) -> AuthToken:
        record = self._get_token(token_id, token_type)
        if record is None or record.revoked or record.expires_at <= datetime.now(UTC):
            raise UnauthorizedError("Invalid or expired token")
        return record

    def _get_token(self, token_id: uuid.UUID, token_type: TokenType) -> AuthToken | None:
        return self.db.scalar(
            select(AuthToken).where(
                AuthToken.id == token_id,
                AuthToken.token_type == token_type,
            )
        )

    def _revoke_token(self, record: AuthToken) -> None:
        record.revoked = True
        self.db.add(record)

    def _get_user_by_email(self, email: str) -> User:
        user = self.db.scalar(
            select(User).where(User.email == email, User.deleted_at.is_(None))
        )
        if user is None:
            raise UnauthorizedError("Invalid email or password")
        return user

    def _get_active_user(self, user_id: uuid.UUID) -> User:
        user = self.db.scalar(
            select(User).where(User.id == user_id, User.deleted_at.is_(None))
        )
        if user is None:
            raise NotFoundError("User not found")
        return user
