"""Small, explicit conversions for the types used by the catalog."""

import math
import re
from datetime import UTC, date, datetime, time
from decimal import Decimal, InvalidOperation
from ipaddress import ip_address
from uuid import UUID

from cassandra.util import Duration


def text(value) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected nonblank text")
    return value.strip()


def uuid_value(value) -> UUID:
    return value if isinstance(value, UUID) else UUID(text(value))


def time_uuid(value) -> UUID:
    result = uuid_value(value)
    if result.version != 1:
        raise ValueError("expected a version 1 UUID")
    return result


def inet(value) -> str:
    return str(ip_address(text(value)))


def decimal_value(value) -> Decimal:
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("expected a decimal number") from exc
    if not number.is_finite():
        raise ValueError("expected a finite number")
    return number


def integer(bits: int = 32):
    """Accept integral floats and numeric strings without silently truncating."""
    limit = 2 ** (bits - 1)

    def convert(value) -> int:
        number = decimal_value(value)
        if number != number.to_integral_value() or not -limit <= number < limit:
            raise ValueError(f"expected a signed {bits}-bit integer")
        return int(number)

    return convert


def floating(value) -> float:
    number = float(str(value))
    if not math.isfinite(number):
        raise ValueError("expected a finite number")
    return number


def boolean(value) -> bool:
    token = str(value).strip().lower()
    if token in ("true", "1", "1.0"):
        return True
    if token in ("false", "0", "0.0"):
        return False
    raise ValueError("expected true, false, 1 or 0")


def date_value(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    return value if isinstance(value, date) else date.fromisoformat(text(value))


def timestamp(value) -> datetime:
    result = value if isinstance(value, datetime) else datetime.fromisoformat(text(value))
    if result.tzinfo is None:
        return result.replace(tzinfo=UTC)
    return result.astimezone(UTC)


def time_value(value) -> time:
    result = value if isinstance(value, time) else time.fromisoformat(text(value))
    if result.tzinfo is not None:
        raise ValueError("expected a time without timezone")
    return result


def month_duration(value) -> Duration:
    if isinstance(value, Duration):
        return value
    match = re.fullmatch(r"([0-9]+)mo", text(value))
    if not match:
        raise ValueError("expected a duration in months, e.g. 12mo")
    return Duration(months=integer()(match[1]))


def sequence(size, convert):
    def parse(value):
        if not isinstance(value, (tuple, list)) or len(value) != size:
            raise ValueError(f"expected exactly {size} items")
        return [convert(item) for item in value]

    return parse


def text_list(value) -> list[str]:
    if not isinstance(value, (list, tuple)):
        raise ValueError("expected a list of strings")
    return [text(item) for item in value]


def text_set(value) -> set[str]:
    if not isinstance(value, (set, list, tuple)):
        raise ValueError("expected a set or list of strings")
    return {text(item) for item in value}


def text_map(value) -> dict[str, str]:
    if not isinstance(value, dict):
        raise ValueError("expected a dictionary of strings")
    return {text(k): text(v) for k, v in value.items()}
