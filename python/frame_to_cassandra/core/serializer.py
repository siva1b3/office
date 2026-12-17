from collections.abc import Mapping

from .exceptions import FieldError
from .fields import Field


class Serializer:
    """Declare destination columns explicitly. Return only populated fields."""

    table: str
    primary_key: tuple[str, ...]
    fields: dict[str, Field]

    @classmethod
    def serialize(cls, row: Mapping, *, warnings: list[FieldError] | None = None) -> dict:
        if not cls.primary_key or not set(cls.primary_key) <= cls.fields.keys():
            raise ValueError("Declare every primary key column in fields")

        values = {}
        for column, field in cls.fields.items():
            required = field.required or column in cls.primary_key
            try:
                value = field.read(row, column)
                if value is None:
                    if required:
                        raise ValueError(f"missing required input {field.source or column!r}")
                    continue
                values[column] = value
            except (ValueError, TypeError, ArithmeticError) as exc:
                error = FieldError(column, str(exc))
                if required or not field.skip_invalid:
                    raise error from exc
                if warnings is not None:
                    warnings.append(error)
        return values
