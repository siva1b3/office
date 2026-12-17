from typing import ClassVar

from ..core import converters as c
from ..core.fields import Field
from ..core.serializer import Serializer
from ..core.validators import nonnegative


def positive_quantity(value: int) -> None:
    if value < 1:
        raise ValueError("quantity must be positive")


class OrderSerializer(Serializer):
    table = "orders"
    primary_key = ("order_id",)
    fields: ClassVar[dict[str, Field]] = {
        "order_id": Field(c.uuid_value, required=True),
        "customer_id": Field(c.uuid_value, required=True),
        "product_id": Field(c.uuid_value, required=True),
        "store_id": Field(c.integer()),
        "quantity": Field(c.integer(), required=True, validate=positive_quantity),
        "unit_price_usd": Field(c.decimal_value, required=True, validate=nonnegative),
        "order_status": Field(c.text),
        "ordered_at": Field(c.timestamp),
        "shipped_at": Field(c.timestamp),
    }
