from decimal import Decimal, InvalidOperation

from ..quota_allocator import RuleValidator
from .base_generator import NumericGenerator


class DecimalGenerator(NumericGenerator):
    """Use integer ticks to keep base-10 precision throughout sampling."""

    extra_fields = ("decimal_places",)
    accepted = (str, int)

    def __init__(self, cql_type, rule, size):
        self.places = RuleValidator.integer(rule.get("decimal_places", 2))
        if not 0 <= self.places <= 1000:
            raise ValueError("decimal_places must be between 0 and 1000")
        self.scale = 10**self.places
        super().__init__(cql_type, rule, size)

    def encode(self, value):
        if type(value) not in self.accepted:
            raise ValueError("invalid numeric literal, quote decimal fractions in YAML")
        try:
            number = Decimal(str(value))
        except InvalidOperation as exc:
            raise ValueError("invalid number") from exc
        if (
            not number.is_finite()
            or abs(number.as_tuple().exponent) > 3000
            or len(number.as_tuple().digits) > 3000
        ):
            raise ValueError("nonfinite value or unsupported numeric magnitude")
        numerator, denominator = number.as_integer_ratio()
        ticks, remainder = divmod(numerator * self.scale, denominator)
        if remainder or ticks.bit_length() > 13000:
            raise ValueError("value exceeds configured scale or supported size")
        return ticks

    def decode(self, ticks):
        return Decimal(f"{ticks}e-{self.places}")
