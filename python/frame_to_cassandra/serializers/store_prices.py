from datetime import UTC, datetime
from typing import ClassVar

from ..core import converters as c
from ..core.fields import Field
from ..core.serializer import Serializer
from ..core.validators import nonnegative


class StorePriceSerializer(Serializer):
    table = "store_prices"
    primary_key = ("store_id", "brand", "sku")
    fields: ClassVar[dict[str, Field]] = {
        "store_id": Field(c.integer(), required=True),
        "brand": Field(c.text, required=True),
        "sku": Field(c.text, required=True),
        "product_id": Field(c.uuid_value, required=True),
        "model_name": Field(c.text),
        "list_price_usd": Field(c.decimal_value, required=True, validate=nonnegative),
        "sale_price_usd": Field(c.decimal_value, validate=nonnegative),
        "sale_starts_at": Field(c.timestamp),
        "sale_ends_at": Field(c.timestamp),
        "updated_at": Field(c.timestamp, default=lambda: datetime.now(UTC)),
    }
