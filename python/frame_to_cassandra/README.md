# Pandas to Cassandra

Run commands from the directory **containing** `frame_to_cassandra/` (here,
`python/` on the host or `/app` in the Python container). The code expects an
existing table. The writer uses explicit serializers and never inspects the schema.

## Use an existing DataFrame and driver session

```python
from frame_to_cassandra.examples.products import insert_products

result = insert_products(session, df)
print(result.inserted, result.existing)

for issue in result.rejected + result.failed + result.skipped_fields:
    print(issue.position, issue.index, issue.column, issue.reason)

retry_candidates = df.iloc[[issue.position for issue in result.failed]]
```

Pass the same Cassandra driver session you use for `session.execute()` and
your own Pandas DataFrame. Your application owns the connection and closes it.
This function needs no environment variables, connection helper or sample data.
You can continue using the same session immediately after the call.

The default destination is `catalog_demo.products`, even if the session has a
different default keyspace. To target another keyspace without changing the
session, call `insert_products(session, df, keyspace="office_catalog")`.

To inspect a single converted row offline, use the serializer directly.

```python
from frame_to_cassandra.serializers.products import ProductSerializer

warnings = []
row = ProductSerializer.serialize(df.iloc[0].to_dict(), warnings=warnings)
```

## Inventory, pricing, customers and orders

Reuse the same session with your own DataFrames. Each call accepts an optional
`keyspace=` argument and defaults to `catalog_demo`.

```python
from frame_to_cassandra.examples.warehouse_inventory import insert_warehouse_inventory
from frame_to_cassandra.examples.store_prices import insert_store_prices
from frame_to_cassandra.examples.customers import insert_customers

inventory_report = insert_warehouse_inventory(session, inventory_df)
price_report = insert_store_prices(session, prices_df)
customer_report, order_report = insert_customers(session, customers_df)
```

When you have orders, pass them as the third argument in the same call.

```python
customer_report, order_report = insert_customers(session, customers_df, orders_df)
```

Omitting orders, passing `None` or passing an empty DataFrame skips the orders
table entirely and returns an empty order report. Customers are written first.
Each supplied order must reference a customer
inserted or confirmed as existing **in that call**. Include existing customers
in the input when retrying. Missing, rejected or failed parents cause an entry
in `order_report.rejected` at the original order position. Other orders proceed.
Successfully written customers remain if an order fails. Product IDs are
validated as UUIDs without querying the products table.

| Serializer | Required inputs | Other rules |
| --- | --- | --- |
| [Inventory](serializers/warehouse_inventory.py) | warehouse_id, aisle_code, bin_number, product_id, quantity_on_hand | Nonnegative quantities. Missing reservations stay unset. |
| [Store prices](serializers/store_prices.py) | store_id, brand, sku, product_id, list_price_usd | Nonnegative prices. Missing promotions stay unset. |
| [Customers](serializers/customers.py) | customer_id, full_name | Missing country_code defaults to US for this demo. |
| [Orders](serializers/orders.py) | order_id, customer_id, product_id, quantity, unit_price_usd | Positive whole quantity, nonnegative price. Shipping date is optional. |

Inventory and pricing default a missing updated_at to the current UTC time.
Review the default country and required fields before using an office feed.

For a linked set of sample frames, generate them together once.

```python
from frame_to_cassandra.sample_dataframes import make_all

frames = make_all(100)
products_df = frames["products"]
inventory_df = frames["warehouse_inventory"]
prices_df = frames["store_prices"]
customers_df = frames["customers"]
orders_df = frames["orders"]
```

Keep these frames for retries. A new call generates fresh product, customer
and order UUIDs. Inventory and price rows use composite keys that repeat
across sample batches. Existing composite keys retain their original product
IDs. Use unused bins and SKUs for a separate batch.

## Product rules

Edit [serializers/products.py](serializers/products.py) to match your feed.

| Input | Behavior |
| --- | --- |
| product_id | Required UUID or UUID string. Supply a stable ID for retries. |
| name | Required nonblank text stored as model_name. |
| price_usd | Required nonnegative decimal. |
| stock_quantity | Optional nonnegative integer. Reject fractional stock. |
| average_rating, image_urls | Report and omit invalid values. Ratings must be in 0–5. |
| warranty_period | Driver Duration or a month string such as 12mo. |
| updated_at, revision_id | Default to current UTC time and a fresh version 1 UUID. Naive timestamps are treated as UTC. |
| last_editor_ip | Always uses the demo address 192.0.2.1. Change this rule before office use. |

Other mapped fields are optional. Invalid values reject the row unless
`skip_invalid=True`. Missing optional columns, None, NaN, NaT and pd.NA use
the default when provided. Otherwise they are omitted using the driver's
`UNSET_VALUE`. Extra input columns are ignored. Empty strings count as values.
The input DataFrame stays unchanged.

## Optional standalone demo

From `/app` in the Python container, activate the environment once and run
the commands you need. Each invocation **writes 100 new rows per affected
table** and leaves them in Cassandra.

```sh
cd /app
. frame_to_cassandra/.venv/bin/activate
export CASSANDRA_HOSTS=cassandra_container

python3 -m frame_to_cassandra.examples.products
python3 -m frame_to_cassandra.examples.warehouse_inventory
python3 -m frame_to_cassandra.examples.store_prices
python3 -m frame_to_cassandra.examples.customers
```

The customers command writes customers and their matching orders. To insert
only customers, run this variant instead.

```sh
python3 -m frame_to_cassandra.examples.customers --customers-only
```

For linked demo products, run products first. The other commands look up
sample model names among the first 1,000 products. With repeated names, they
use the first match. If the complete set is unavailable, they print a warning
and generate standalone IDs. The demos add random suffixes to aisle codes and
SKUs so subsequent runs use new composite keys. These changes only affect the
command-line demos. Your application keeps its original IDs and keys.

For a standalone installation, activate your environment and run
`python -m frame_to_cassandra.examples.products`. The connection helper reads
`CASSANDRA_HOSTS` (comma-separated, defaults to localhost) and `CASSANDRA_PORT`
(9042). Only the example reads `CASSANDRA_KEYSPACE` (catalog_demo) for its write.
The demo helper does not configure TLS. Use your office's configured driver
session for TLS, authentication and network policies.

## Write behavior

- Each call prepares one parameterized INSERT IF NOT EXISTS for valid rows.
  Existing keys are never updated. Conditional inserts cost more than upserts.
- The first valid occurrence of a key wins within a frame. Later duplicates
  are rejected, including across chunks.
- Adjust `concurrency=16` and `chunk_size=500` on insert_dataframe. Chunks
  bound work in flight. Seen keys and issue lists are kept for the whole call.
- `inserted + existing + len(rejected) + len(failed)` equals the row count
  when the call returns. Skipped fields are warnings, counted separately.
  Use zero-based `issue.position` with `df.iloc` even for duplicate index labels.
- Rejected rows need input fixes. A failed write may have timed out after
  Cassandra applied it. Retry with the same primary key. Connection, preparation
  and configuration errors propagate. There is no transaction across rows.

## Add another table

### Generate a starting serializer offline

[generate_serializer.py](generate_serializer.py) uses only the Python standard
library. It reads CQL as text and never connects to Cassandra or executes CQL.
From `/app`, run the command below, paste one CREATE TABLE statement, press
Enter and then Ctrl+D on a new line to print the Python source.

```sh
python3 -m frame_to_cassandra.generate_serializer
```

For a file containing several tables, select one and save a new module.
The generator refuses to overwrite an existing file.

```sh
python3 -m frame_to_cassandra.generate_serializer schema.cql \
  --table catalog_demo.store_prices \
  -o frame_to_cassandra/serializers/store_prices_draft.py
```

Or call the function with a string.

```python
from frame_to_cassandra.generate_serializer import generate_serializer

source = generate_serializer("CREATE TABLE demo.items (id uuid PRIMARY KEY, name text);")
print(source)
```

Review the output before using it. The table, primary key and converters come
from CQL. The generator sets `required=True` on every partition and clustering
column. Other fields are optional. Add your own aliases, defaults, validators
and additional required fields as needed. Use
`--class-name` to override the suggested class name.

The parser supports the catalog's scalar types, text collections, uniform
tuples, numeric vectors and inline or composite primary keys. It flattens
compound partition keys for the writer. Unsupported types raise an error.
The duration converter accepts driver Duration objects or month strings.

### Write a serializer manually

Create a serializer with the exact destination names and every key component.
Reuse the same writer and pass the new class instead of ProductSerializer.

```python
from frame_to_cassandra.core import converters as c
from frame_to_cassandra.core.fields import Field
from frame_to_cassandra.core.serializer import Serializer

class BinSerializer(Serializer):
    table = "warehouse_inventory"
    primary_key = ("warehouse_id", "aisle_code", "bin_number")
    fields = {
        "warehouse_id": Field(c.integer()),
        "aisle_code": Field(c.text),
        "bin_number": Field(c.integer()),
        "quantity_reserved": Field(c.integer(), source="reserved", default=0),
    }
```

A converter takes a value and returns a driver-compatible value. A validator
raises ValueError for invalid data. A callable default runs once per missing
value. A fixed value overrides input. Only declared columns are sent.

## Air-gapped setup

Tested with CPython 3.13 on Linux x86-64 and Cassandra 5.0.9. Use Python 3.12+
with compatible wheels. On a connected machine matching the office Python
version, OS and architecture, collect both direct and transitive dependencies.

```sh
python -m pip download --only-binary=:all: -d wheels -r frame_to_cassandra/requirements.txt
```

Transfer the source folder (exclude .venv and caches) and wheels directory
through your approved process. On the offline machine run the following
from their parent directory. These commands use a POSIX shell.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install --no-index --find-links wheels -r frame_to_cassandra/requirements.txt
python -m pip check
python -m unittest discover -s frame_to_cassandra/tests -t . -v
```

The default tests run without a server. The optional live tests need a
disposable environment with read, insert and delete access to all five
`catalog_demo` tables. They write 100 temporary rows per table with isolated
keys, retry each insert, read the values back and remove the test rows.

```sh
CASSANDRA_HOSTS=localhost RUN_CASSANDRA_TESTS=1 \
  python -m unittest discover -s frame_to_cassandra/tests -t . -v
```
