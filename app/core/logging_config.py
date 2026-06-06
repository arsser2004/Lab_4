"""Настройка логирования с маскировкой паролей и JWT в сообщениях."""

import logging
import re

_REDACT_RULES: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r'("(?:password|new_password|client_secret|reset_token)"\s*:\s*)"[^"]*"', re.I),
        r'\1"***"',
    ),
    (
        re.compile(
            r'("(?:access_token|refresh_token|authorization)"\s*:\s*)"[^"]*"',
            re.I,
        ),
        r'\1"***"',
    ),
    (re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]+", re.I), "Bearer ***"),
    (re.compile(r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"), "***JWT***"),
    (re.compile(r"password=\S+", re.I), "password=***"),
]


def _redact_message(message: str) -> str:
    redacted = message
    for pattern, replacement in _REDACT_RULES:
        redacted = pattern.sub(replacement, redacted)
    return redacted


class SensitiveDataFilter(logging.Filter):
    """Маскирует пароли и токены в логах приложения."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = _redact_message(record.msg)
        if record.args:
            record.args = tuple(
                _redact_message(arg) if isinstance(arg, str) else arg for arg in record.args
            )
        return True


def setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    sensitive_filter = SensitiveDataFilter()
    for handler in logging.root.handlers:
        handler.addFilter(sensitive_filter)
    logging.getLogger("uvicorn.access").addFilter(sensitive_filter)
    logging.getLogger("uvicorn.error").addFilter(sensitive_filter)
