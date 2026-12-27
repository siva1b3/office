# Rule guides

Choose the guide for the CQL type reported by schema inspection. Each guide gives accepted fields, defaults and examples.

- Numeric values — [integer](integer.md), [float](float.md) and [decimal](decimal.md).
- Text and coordinates — [text](text.md) and [geographic coordinates](geographic_coordinates.md).
- IDs and flags — [UUID](uuid.md) and [boolean](boolean.md).
- Dates and times — [date](date.md), [time](time.md) and [timestamp](timestamp.md).
- Relationships — [parent and child tables](parent_child_relationships.md).

Only configure columns that need generated values. Every primary key must be generated or inherited. Consult the [examples](../examples/README.md) for reusable YAML blocks.
