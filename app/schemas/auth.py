"""DTO запросов и ответов модуля авторизации (без чувствительных полей в ответах)."""

import uuid
from datetime import datetime
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.schemas.validators import normalize_phone, validate_password_strength

StrongPassword = Annotated[
    str,
    Field(
        min_length=8,
        max_length=128,
        description="Мин. 8 символов: заглавная, строчная, цифра, спецсимвол",
        json_schema_extra={"format": "password"},
    ),
]


class RegisterRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "student@example.com",
                "password": "Password1!",
                "phone": "+79001234567",
            }
        }
    )

    email: EmailStr = Field(..., description="Email пользователя", examples=["student@example.com"])
    password: StrongPassword
    phone: str | None = Field(
        default=None,
        max_length=32,
        description="Телефон в международном формате (необязательно)",
        examples=["+79001234567"],
    )

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        return validate_password_strength(value)

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        return normalize_phone(value)


class LoginRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {"email": "student@example.com", "password": "Password1!"}
        }
    )

    email: EmailStr = Field(..., description="Email", examples=["student@example.com"])
    password: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Пароль",
        json_schema_extra={"format": "password"},
    )


class ForgotPasswordRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"email": "student@example.com"}})

    email: EmailStr = Field(..., description="Email для отправки ссылки сброса")


class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "student@example.com",
                "reset_token": "token-from-forgot-password-endpoint",
                "new_password": "NewPass2@word",
            }
        }
    )

    email: EmailStr
    reset_token: str = Field(..., min_length=16, max_length=256, description="Одноразовый токен сброса")
    new_password: StrongPassword

    @field_validator("new_password")
    @classmethod
    def check_new_password(cls, value: str) -> str:
        return validate_password_strength(value)


class ForgotPasswordResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "detail": "If an account with this email exists, password reset instructions have been sent",
                "reset_token": None,
            }
        }
    )

    detail: str = Field(..., description="Унифицированное сообщение (без раскрытия наличия email)")
    reset_token: str | None = Field(
        default=None,
        description="Только при PASSWORD_RESET_EXPOSE_TOKEN=true (локальная отладка)",
    )


class UserProfileResponse(BaseModel):
    """Публичный профиль: без password_hash, salt, yandex_id и токенов."""

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "student@example.com",
                "phone": "+79001234567",
                "createdAt": "2026-05-29T12:00:00.000Z",
            }
        },
    )

    id: uuid.UUID = Field(..., description="UUID пользователя", examples=["550e8400-e29b-41d4-a716-446655440000"])
    email: str | None = Field(None, description="Email")
    phone: str | None = Field(None, description="Телефон")
    created_at: datetime = Field(..., serialization_alias="createdAt", description="Дата регистрации (UTC)")

    @classmethod
    def from_user(cls, user: object) -> Self:
        return cls(
            id=user.id,  # type: ignore[attr-defined]
            email=user.email,  # type: ignore[attr-defined]
            phone=user.phone,  # type: ignore[attr-defined]
            created_at=user.created_at,  # type: ignore[attr-defined]
        )
