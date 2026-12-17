from generate_serializer import generate_serializer

cql = """
CREATE TABLE IF NOT EXISTS catalog_demo.warehouse_inventory (
    warehouse_id          int,
    aisle_code            text,
    bin_number            int,
    product_id            uuid,
    quantity_on_hand      int,
    quantity_reserved     int,
    reorder_threshold     int,
    bin_capacity          int,
    last_counted_at       timestamp,
    updated_at            timestamp,
    PRIMARY KEY (warehouse_id, aisle_code, bin_number)
);
"""

print(generate_serializer(cql))
