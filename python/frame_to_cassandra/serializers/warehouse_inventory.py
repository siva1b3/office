from datetime import UTC, datetime
from typing import ClassVar

from ..core import converters as c
from ..core.fields import Field
from ..core.serializer import Serializer
from ..core.validators import nonnegative


class WarehouseInventorySerializer(Serializer):
    table = "warehouse_inventory"
    primary_key = ("warehouse_id", "aisle_code", "bin_number")
    fields: ClassVar[dict[str, Field]] = {
        "warehouse_id": Field(c.integer(), required=True),
        "aisle_code": Field(c.text, required=True),
        "bin_number": Field(c.integer(), required=True),
        "product_id": Field(c.uuid_value, required=True),
        "quantity_on_hand": Field(c.integer(), required=True, validate=nonnegative),
        "quantity_reserved": Field(c.integer(), validate=nonnegative),
        "reorder_threshold": Field(c.integer(), validate=nonnegative),
        "bin_capacity": Field(c.integer(), validate=nonnegative),
        "last_counted_at": Field(c.timestamp),
        "updated_at": Field(c.timestamp, default=lambda: datetime.now(UTC)),
    }
