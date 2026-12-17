"""Synthetic inputs for the five catalog serializers. No database connection needed.

Each call generates fresh UUID strings. Use make_all() for a linked batch, or
pass product_ids=products["product_id"].tolist() with the same row count when
building related frames separately. Reuse the original frames for retries.
"""

from decimal import Decimal
from uuid import uuid4

import pandas as pd

DEFAULT_ROWS = 100
AS_OF = pd.Timestamp("2026-06-01 12:00:00", tz="UTC")
BRANDS = ("Aster", "Summit", "Northstar", "Lumen", "Cobalt")
FIRST_NAMES = "Maya Theo Nora Eli Priya Alex Sam Hana Kai Lena".split()
LAST_NAMES = "Chen Reed Patel Silva Okafor Park Khan Lopez Tran Bell".split()


def _indices(n: int, product_ids: list[str] | None = None) -> range:
    if n < 1:
        raise ValueError("Row count must be positive")
    if product_ids is not None and len(product_ids) != n:
        raise ValueError("Provide one product ID per row")
    return range(n)


def _laptop(i: int, product_ids: list[str] | None = None) -> dict:
    """Use the corresponding product ID when building a related frame."""
    brand = BRANDS[i % len(BRANDS)]
    return {
        "product_id": product_ids[i] if product_ids is not None else str(uuid4()),
        "brand": brand,
        "model_name": f"{brand} {'Pro' if i % 2 else 'Air'} {i + 1:03}",
        "price_usd": f"{699 + 200 * (i % 2) + 50 * (i % 5)}.99",
        "stock_quantity": float(10 + (i * 17) % 80),
    }


def _store_id(i: int) -> int:
    return 101 + i // 20


def make_products(n: int = DEFAULT_ROWS) -> pd.DataFrame:
    """Map name to model_name. Convert string prices, dates and float stock."""
    rows = []
    for i in _indices(n):
        pro = i % 2 == 1
        rows.append({
            **_laptop(i),
            "cpu_model": "Ryzen 7 7840HS" if pro else "Core i5-1235U",
            "gpu_model": "Radeon 780M" if pro else "Iris Xe",
            "average_rating": None if i % 10 == 2 else 3.5 + (i % 16) / 10,
            "has_touchscreen": pro,
            "cpu_cores": 8 if pro else 10,
            "cpu_base_clock_ghz": 3.8 if pro else 1.3,
            "battery_capacity_wh": 75 if pro else 54,
            "charger_power_w": 90 if pro else 65,
            "ram_gb": 32 if pro else 16,
            "storage_bytes": 1_000_000_000_000 if pro else 512_000_000_000,
            "weight_kg": 1.85 if pro else 1.32,
            "screen_resolution_px": (2560, 1600) if pro else (1920, 1200),
            "screen_size_inches": 16.0 if pro else 14.0,
            "refresh_rate_hz": 120 if pro else 60,
            "brightness_nits": 400 if pro else 300,
            "dimensions_mm": [358.0, 250.0, 21.0] if pro else [314.0, 220.0, 16.5],
            "image_urls": None if i % 12 == 1 else [f"https://images.example/{i}.jpg"],
            "ports": {"USB-C", "HDMI"},
            "specifications": {"os": "Linux" if pro else "Windows 11", "wifi": "6E"},
            "release_date": f"2025-{1 + i % 12:02}-01",
            "dispatch_cutoff_utc": "16:30:00",
            "warranty_period": "24mo" if pro else "12mo",
        })
    # Leave updated_at, revision_id and last_editor_ip for the serializer.
    return pd.DataFrame(rows).rename(columns={"model_name": "name"})


def make_warehouse_inventory(
    n: int = DEFAULT_ROWS, *, product_ids: list[str] | None = None
) -> pd.DataFrame:
    """Float quantities, nullable reservations and no updated_at."""
    rows = []
    for i in _indices(n, product_ids):
        laptop = _laptop(i, product_ids)
        rows.append({
            "warehouse_id": 101 + i // 25,
            "aisle_code": f"B{1 + (i // 5) % 5}",
            "bin_number": 1 + i % 5,
            "product_id": laptop["product_id"],
            "quantity_on_hand": laptop["stock_quantity"],
            "quantity_reserved": pd.NA if i % 10 == 1 else i % 6,
            "reorder_threshold": 15,
            "bin_capacity": 100,
            "last_counted_at": AS_OF - pd.Timedelta(hours=i),
        })
    return pd.DataFrame(rows).astype({"quantity_reserved": "Int64"})


def make_store_prices(
    n: int = DEFAULT_ROWS, *, product_ids: list[str] | None = None
) -> pd.DataFrame:
    """String prices. Some products have no promotion or sale dates."""
    rows = []
    for i in _indices(n, product_ids):
        laptop = _laptop(i, product_ids)
        sale_price = _sale_price(i, laptop["price_usd"])
        rows.append({
            "store_id": _store_id(i),
            "brand": laptop["brand"],
            "sku": f"FRAME-{i + 1:04}",
            "product_id": laptop["product_id"],
            "model_name": laptop["model_name"],
            "list_price_usd": laptop["price_usd"],
            "sale_price_usd": sale_price,
            "sale_starts_at": AS_OF - pd.Timedelta(days=30) if sale_price is not None else pd.NaT,
            "sale_ends_at": AS_OF + pd.Timedelta(days=7) if sale_price is not None else pd.NaT,
        })
    return pd.DataFrame(rows)


def _sale_price(i: int, price: str) -> str | None:
    if i % 5 == 1:
        return None
    return str(Decimal(price) - Decimal("50.00"))


def _customers(n: int = DEFAULT_ROWS) -> pd.DataFrame:
    """Nullable phone numbers, float points and no country_code."""
    rows = []
    for i in _indices(n):
        first = FIRST_NAMES[i % len(FIRST_NAMES)]
        last = LAST_NAMES[(i // len(FIRST_NAMES)) % len(LAST_NAMES)]
        rows.append({
            "customer_id": str(uuid4()),
            "full_name": f"{first} {last}",
            "email": f"{first}.{last}.{i}@example.com".lower(),
            "phone": None if i % 8 == 1 else f"+1-202-555-01{i % 100:02}",
            "city": ("Denver", "Seattle", "Austin", "Boston", "Chicago")[i % 5],
            "loyalty_points": float((i * 47) % 1000),
            "created_at": AS_OF - pd.Timedelta(days=100 + i),
        })
    return pd.DataFrame(rows)


def make_customers_and_orders(
    n: int = DEFAULT_ROWS, *, product_ids: list[str] | None = None
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (customers, orders) with n rows each and shared customer IDs."""
    customers = _customers(n)
    # Cycle through the first 80% to include repeat buyers and customers without orders.
    buyer_ids = customers["customer_id"].head(max(1, n * 4 // 5)).tolist()
    rows = []
    for i in _indices(n, product_ids):
        laptop = _laptop(i, product_ids)
        price = laptop["price_usd"]
        ordered = AS_OF - pd.Timedelta(hours=6 * (i % 100))
        pending = ordered > AS_OF - pd.Timedelta(days=1)
        rows.append({
            "order_id": str(uuid4()),
            "customer_id": buyer_ids[i % len(buyer_ids)],
            "product_id": laptop["product_id"],
            "store_id": _store_id(i),
            "quantity": float(1 + i % 3),
            "unit_price_usd": _sale_price(i, price) or price,
            "order_status": "pending" if pending else "shipped",
            "ordered_at": ordered,
            "shipped_at": pd.NaT if pending else ordered + pd.Timedelta(days=1),
        })
    return customers, pd.DataFrame(rows)


def make_all(n: int = DEFAULT_ROWS) -> dict[str, pd.DataFrame]:
    """Build a matching set of inputs with n rows per table."""
    products = make_products(n)
    product_ids = products["product_id"].tolist()
    customers, orders = make_customers_and_orders(n, product_ids=product_ids)
    return {
        "products": products,
        "warehouse_inventory": make_warehouse_inventory(n, product_ids=product_ids),
        "store_prices": make_store_prices(n, product_ids=product_ids),
        "customers": customers,
        "orders": orders,
    }


if __name__ == "__main__":
    for table, frame in make_all().items():
        missing = frame.isna().sum()
        print(f"\n{table}: {len(frame)} rows, {len(frame.columns)} columns")
        print("Null counts:", missing[missing > 0].to_dict())
        print(frame.head(3).to_string(index=False))
