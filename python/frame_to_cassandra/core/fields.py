from collections.abc import Callable, Mapping
from dataclasses import dataclass

from .validators import missing


@dataclass(frozen=True)
class Field:
    """Read a source column or fixed value, supply a default, convert and validate."""

    convert: Callable
    source: str | None = None
    required: bool = False
    default: object = None
    fixed: object = None
    validate: Callable | None = None
    skip_invalid: bool = False

    def read(self, row: Mapping, column: str):
        value = self.fixed if self.fixed is not None else row.get(self.source or column)
        if missing(value):
            value = self.default() if callable(self.default) else self.default
        if missing(value):
            return None

        value = self.convert(value)
        if missing(value):
            raise ValueError("conversion returned a missing value")
        if self.validate:
            self.validate(value)
        return value
