"""Стандартные описания HTTP-ответов для OpenAPI."""

VALIDATION_ERROR_EXAMPLE = {
    "detail": "Validation failed",
    "errors": [{"field": "email", "message": "value is not a valid email address"}],
}

UNAUTHORIZED_EXAMPLE = {"detail": "Authentication required"}
FORBIDDEN_EXAMPLE = {"detail": "You do not have permission to access this event"}
NOT_FOUND_EXAMPLE = {"detail": "Event not found"}
CONFLICT_EXAMPLE = {"detail": "User with this email already exists"}
INTERNAL_ERROR_EXAMPLE = {"detail": "Internal server error"}


def _json_example(example: dict) -> dict:
    return {"content": {"application/json": {"example": example}}}


RESPONSE_400 = {
    "description": "Ошибка валидации входных данных",
    **_json_example(VALIDATION_ERROR_EXAMPLE),
}
RESPONSE_401 = {
    "description": "Требуется авторизация",
    **_json_example(UNAUTHORIZED_EXAMPLE),
}
RESPONSE_403 = {
    "description": "Недостаточно прав",
    **_json_example(FORBIDDEN_EXAMPLE),
}
RESPONSE_404 = {
    "description": "Ресурс не найден",
    **_json_example(NOT_FOUND_EXAMPLE),
}
RESPONSE_409 = {
    "description": "Конфликт данных",
    **_json_example(CONFLICT_EXAMPLE),
}
RESPONSE_500 = {
    "description": "Внутренняя ошибка сервера",
    **_json_example(INTERNAL_ERROR_EXAMPLE),
}

PUBLIC_ERRORS = {400: RESPONSE_400, 500: RESPONSE_500}
AUTH_PUBLIC_ERRORS = {400: RESPONSE_400, 401: RESPONSE_401, 409: RESPONSE_409, 500: RESPONSE_500}
PROTECTED_ERRORS = {
    400: RESPONSE_400,
    401: RESPONSE_401,
    403: RESPONSE_403,
    500: RESPONSE_500,
}
EVENT_READ_ERRORS = {**PROTECTED_ERRORS, 404: RESPONSE_404}
EVENT_WRITE_ERRORS = {**EVENT_READ_ERRORS, 409: RESPONSE_409}
