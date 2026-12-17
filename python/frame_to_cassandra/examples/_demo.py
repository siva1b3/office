"""Command-line helpers only. Application code supplies its own session and frames."""

import os
from uuid import uuid4

from ..config.database import open_session
from ..sample_dataframes import make_products


def _product_ids(session, keyspace):
    """Reuse existing sample products by model, even across separate demo commands."""
    if not keyspace.isascii() or not keyspace.isidentifier():
        raise ValueError("Invalid keyspace name")
    models = make_products()["name"]
    query = f'SELECT model_name, product_id FROM "{keyspace}".products LIMIT 1000'
    by_name = {}
    for row in session.execute(query):
        by_name.setdefault(row.model_name, str(row.product_id))
    if not all(name in by_name for name in models):
        print("No complete sample catalog in the first 1000 products. Using standalone product IDs.")
        return None
    return [by_name[name] for name in models]


def run_demo(insert, generate, *tables):
    """Generate one sample batch and report each affected table separately."""
    keyspace = os.getenv("CASSANDRA_KEYSPACE", "catalog_demo")
    with open_session() as session:
        if tables in (("products",), ("customers",)):
            data = generate()
        else:
            data = generate(product_ids=_product_ids(session, keyspace))

        frames = data if isinstance(data, tuple) else (data,)
        # These primary keys do not include the product UUID.
        for table, frame in zip(tables, frames, strict=True):
            column = {"warehouse_inventory": "aisle_code", "store_prices": "sku"}.get(table)
            if column:
                frame[column] = frame[column] + "-" + uuid4().hex

        result = insert(session, *frames, keyspace=keyspace)
        if tables == ("customers",):
            result, _ = result  # The optional orders report is empty.

    reports = result if isinstance(result, tuple) else (result,)
    for table, frame, report in zip(tables, frames, reports, strict=True):
        print(f"{table} | Rows: {len(frame)}, inserted: {report.inserted}, "
              f"existing: {report.existing}, rejected: {len(report.rejected)}, "
              f"failed: {len(report.failed)}, skipped invalid fields: {len(report.skipped_fields)}")
        for label in ("rejected", "failed", "skipped_fields"):
            for issue in getattr(report, label):
                print(label, issue)
    if any(report.rejected or report.failed for report in reports):
        raise SystemExit(1)
