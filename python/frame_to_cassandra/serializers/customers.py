from typing import ClassVar

from ..core import converters as c
from ..core.fields import Field
from ..core.serializer import Serializer
from ..core.validators import nonnegative


class CustomerSerializer(Serializer):
    table = "customers"
    primary_key = ("customer_id",)
    fields: ClassVar[dict[str, Field]] = {
        "customer_id": Field(c.uuid_value, required=True),
        "full_name": Field(c.text, required=True),
        "email": Field(c.text),
        "phone": Field(c.text),
        "city": Field(c.text),
        "country_code": Field(c.text, default="US"),  # Sample feed contains US cities.
        "loyalty_points": Field(c.integer(), validate=nonnegative),
        "created_at": Field(c.timestamp),
    }
