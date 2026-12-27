# Data generation rules · V7

Use this reference to choose a generator for one column at a time. Each guide repeats its own defaults, constraints and examples so you can use it independently. The ten column YAML files are a catalog of examples with illustrative column names. Each example has a `columns` mapping. Copy a column block, rename it and adjust its values when you write a table configuration.

The examples describe independent column rules. To run the loader, see the [project instructions](../../README.md).

## Optional columns

Omit the entire block for any non-key field you do not want to generate. A configured null quota generates a field with a null value for selected rows. Omitting the block excludes that field from the INSERT for all rows. Every primary key column needs a rule or an inherited value. See the [examples index](examples/README.md) and [guides index](guides/README.md).

## Relate tables

Use the [parent-child guide](guides/parent_child_relationships.md) and [small insertion plan](examples/parent_child_relationships.yaml) for parent keys, renamed child columns, row counts and failure behavior. Relationship settings belong in the main configuration. Each table YAML contains rules only for independently generated columns.

## Find a rule

| Category | Cassandra types | Generators | Guide | YAML examples |
|---|---|---|---|---|
| Integer | `smallint`, `int`, `bigint` | random, choice, sequence, fixed | [integer.md](guides/integer.md) | [integer.yaml](examples/integer.yaml) |
| Floating-point | `float` | random, choice, fixed | [float.md](guides/float.md) | [float.yaml](examples/float.yaml) |
| Decimal | `decimal` | random, choice, fixed | [decimal.md](guides/decimal.md) | [decimal.yaml](examples/decimal.yaml) |
| Text | `text` | random, choice, sequence, fixed | [text.md](guides/text.md) | [text.yaml](examples/text.yaml) |
| Geographic coordinates | `text` | geographic | [geographic_coordinates.md](guides/geographic_coordinates.md) | [geographic_coordinates.yaml](examples/geographic_coordinates.yaml) |
| Boolean | `boolean` | random, fixed | [boolean.md](guides/boolean.md) | [boolean.yaml](examples/boolean.yaml) |
| UUID | `uuid` | uuid, fixed | [uuid.md](guides/uuid.md) | [uuid.yaml](examples/uuid.yaml) |
| Date | `date` | random, choice, fixed | [date.md](guides/date.md) | [date.yaml](examples/date.yaml) |
| Time | `time` | random, choice, fixed | [time.md](guides/time.md) | [time.yaml](examples/time.yaml) |
| Timestamp | `timestamp` | random, choice, fixed | [timestamp.md](guides/timestamp.md) | [timestamp.yaml](examples/timestamp.yaml) |

## Reading an example

A generator selects the method for one column. For example, a `choice` field takes a list, while a `sequence` field takes a start and step. Each guide states which settings apply to each method. The examples spell out the default generator to make the choice visible.

**Three ways a value can be absent or unusual**

| Value | Meaning | Setting |
|---|---|---|
| null | Missing value | `null_percentage` |
| `""` | Present string with zero characters | `empty_percentage` |
| 0 | Present number whose value is zero | `zero_percentage` |

**Defaults** include two decimal places, 50% true among populated booleans, sequential numbering from 1, and UTC timestamps. Percentages specify counts for a run, with rounding when necessary. With seven rows and 10% nulls, the raw shares are 0.7 null and 6.3 populated. The result is six populated rows and one null, assigned to shuffled positions.

There are no settings for `unique`, `distribution`, `negative_percentage` or `duplicate_percentage`. Random draws use equal probabilities. Choose negative bounds to allow negative numbers. Repeated choices are allowed. The loader checks complete primary keys during generation and uses conditional writes to protect stored rows.

The category split is for learning and reference. Use one main configuration and one YAML file per table.

## Technical references

- [Apache Cassandra 5.0 data types](https://cassandra.apache.org/doc/latest/cassandra/developing/cql/types.html) covers storage widths and date/time precision.
- [Apache Cassandra primary keys](https://cassandra.apache.org/doc/latest/cassandra/developing/cql/ddl.html) explains how the complete key identifies each row.

The generator names, defaults, percentage calculations and YAML restrictions are project design choices.
