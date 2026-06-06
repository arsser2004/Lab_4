"""Валидаторы email/телефона и сложности пароля для Pydantic-схем."""

import re

_PHONE_PATTERN = re.compile(r"^\+?[0-9]{10,15}$")
_PASSWORD_UPPER = re.compile(r"[A-ZА-ЯЁ]")
_PASSWORD_LOWER = re.compile(r"[a-zа-яё]")
_PASSWORD_DIGIT = re.compile(r"\d")
_PASSWORD_SPECIAL = re.compile(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>/?`~]")


def normalize_phone(value: str) -> str:
    """Нормализует и проверяет номер телефона (10–15 цифр, опциональный +)."""
    normalized = value.strip().replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    if not _PHONE_PATTERN.fullmatch(normalized):
        raise ValueError("Invalid phone number format")
    return normalized


def validate_password_strength(password: str) -> str:
    """Сложность пароля: длина, регистр, цифра, спецсимвол."""
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")
    if len(password) > 128:
        raise ValueError("Password must be at most 128 characters long")
    if not _PASSWORD_UPPER.search(password):
        raise ValueError("Password must contain at least one uppercase letter")
    if not _PASSWORD_LOWER.search(password):
        raise ValueError("Password must contain at least one lowercase letter")
    if not _PASSWORD_DIGIT.search(password):
        raise ValueError("Password must contain at least one digit")
    if not _PASSWORD_SPECIAL.search(password):
        raise ValueError("Password must contain at least one special character")
    return password
