# Column generators

This is an internal subpackage. Copy the whole data_generation folder for reuse. Applications import DataGenerator from its parent package.

[base_generator.py](base_generator.py) implements shared column, numeric and temporal behaviour. Each generator validates its rule and supplies a source that draws a typed value.

| File | Values |
|---|---|
| [integer_generator.py](integer_generator.py) | smallint, int and bigint with range checks |
| [float_generator.py](float_generator.py) | Cassandra float precision before key comparison |
| [decimal_generator.py](decimal_generator.py) | Exact decimal values using an integer grid |
| [boolean_generator.py](boolean_generator.py) | Boolean values with the true quota applied to non-null values |
| [text_generator.py](text_generator.py) | Random, fixed, choice or sequence strings |
| [geographic_coordinate_generator.py](geographic_coordinate_generator.py) | Latitude, longitude or coordinate pairs in text columns |
| [uuid_generator.py](uuid_generator.py) | Random UUIDs or fixed canonical IDs |
| [date_generator.py](date_generator.py) | Calendar dates |
| [time_generator.py](time_generator.py) | Time of day |
| [timestamp_generator.py](timestamp_generator.py) | UTC timestamps with millisecond precision |

To add a generator, implement the relevant base methods, register the class in [generator_registry.py](../generator_registry.py) and add a small public-interface test. Define the source capacity and whether it can be redrawn for duplicate keys. See the [rule catalog](../../docs/data_generation_rules/README.md).
