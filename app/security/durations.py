import re
from datetime import timedelta

_DURATION_PATTERN = re.compile(r"^(\d+)([smhd])$", re.IGNORECASE)

_UNITS = {
    "s": lambda n: timedelta(seconds=n),
    "m": lambda n: timedelta(minutes=n),
    "h": lambda n: timedelta(hours=n),
    "d": lambda n: timedelta(days=n),
}


def parse_duration(value: str) -> timedelta:
    """Парсит строки вида 15m, 7d, 1h из конфигурации JWT."""
    normalized = value.strip().lower()
    match = _DURATION_PATTERN.fullmatch(normalized)
    if not match:
        raise ValueError(f"Unsupported duration format: {value!r}")
    amount = int(match.group(1))
    unit = match.group(2)
    if amount <= 0:
        raise ValueError(f"Duration must be positive: {value!r}")
    return _UNITS[unit](amount)
