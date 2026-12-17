"""Product-specific rules. Edit this file to adapt the incoming feed."""

from datetime import UTC, datetime
from uuid import uuid1
from typing import ClassVar

from ..core import converters as c
from ..core.fields import Field
from ..core.serializer import Serializer
from ..core.validators import between, nonnegative


def utc_now():
    return datetime.now(UTC)


_resolution = c.sequence(2, c.integer())


class ProductSerializer(Serializer):
    table = "products"
    primary_key = ("product_id",)
    fields: ClassVar[dict[str, Field]] = {
        "product_id": Field(c.uuid_value, required=True),
        "model_name": Field(c.text, source="name", required=True),
        "brand": Field(c.text),
        "cpu_model": Field(c.text),
        "gpu_model": Field(c.text),
        "price_usd": Field(c.decimal_value, required=True, validate=nonnegative),
        "stock_quantity": Field(c.integer(), validate=nonnegative),
        "average_rating": Field(c.floating, validate=between(0, 5), skip_invalid=True),
        "has_touchscreen": Field(c.boolean),
        "cpu_cores": Field(c.integer(8)),
        "cpu_base_clock_ghz": Field(c.floating),
        "battery_capacity_wh": Field(c.floating),
        "charger_power_w": Field(c.integer()),
        "ram_gb": Field(c.integer(16)),
        "storage_bytes": Field(c.integer(64)),
        "weight_kg": Field(c.floating),
        "screen_resolution_px": Field(lambda v: tuple(_resolution(v))),
        "screen_size_inches": Field(c.floating),
        "refresh_rate_hz": Field(c.integer()),
        "brightness_nits": Field(c.integer()),
        "dimensions_mm": Field(c.sequence(3, c.floating)),
        "image_urls": Field(c.text_list, skip_invalid=True),
        "ports": Field(c.text_set),
        "specifications": Field(c.text_map),
        "release_date": Field(c.date_value),
        "dispatch_cutoff_utc": Field(c.time_value),
        "warranty_period": Field(c.month_duration),
        "updated_at": Field(c.timestamp, default=utc_now),
        "revision_id": Field(c.time_uuid, default=uuid1),
        "last_editor_ip": Field(c.inet, fixed="192.0.2.1"),  # Demo address
    }
