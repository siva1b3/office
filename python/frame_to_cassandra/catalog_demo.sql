DROP KEYSPACE IF EXISTS catalog_demo;

CREATE KEYSPACE IF NOT EXISTS catalog_demo
WITH replication = {
    'class': 'SimpleStrategy',
    'replication_factor': 1
}
AND durable_writes = true;


DROP TABLE IF EXISTS catalog_demo.products;

CREATE TABLE IF NOT EXISTS catalog_demo.products (

    -- Product Identity
    product_id            uuid PRIMARY KEY,
    model_name            text,
    brand                 text,
    cpu_model             text,
    gpu_model             text,

    -- Pricing and Inventory
    price_usd             decimal,
    stock_quantity        int,
    average_rating        float,

    -- Hardware Specifications
    has_touchscreen       boolean,
    cpu_cores             tinyint,
    cpu_base_clock_ghz    float,
    battery_capacity_wh   float,
    charger_power_w       int,
    ram_gb                smallint,
    storage_bytes         bigint,
    weight_kg             double,

    -- Display Specifications
    screen_resolution_px  tuple<int, int>,
    screen_size_inches    float,
    refresh_rate_hz       int,
    brightness_nits       int,

    -- Dimensions and Collections
    dimensions_mm         vector<float, 3>,
    image_urls            list<text>,
    ports                 set<text>,
    specifications        map<text, text>,

    -- Date and Time
    release_date          date,
    dispatch_cutoff_utc   time,
    warranty_period       duration,
    updated_at            timestamp,

    -- Audit Information
    revision_id           timeuuid,
    last_editor_ip        inet

) WITH comment = 'Laptop catalog with one row per hardware configuration';

DROP TABLE IF EXISTS catalog_demo.warehouse_inventory;

-- Table 2: One laptop configuration per warehouse bin.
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

DROP TABLE IF EXISTS catalog_demo.store_prices;

-- Table 3: Look up prices by store, brand and laptop SKU.
CREATE TABLE IF NOT EXISTS catalog_demo.store_prices (
    store_id              int,
    brand                 text,
    sku                   text,
    product_id            uuid,
    model_name            text,
    list_price_usd        decimal,
    sale_price_usd        decimal,
    sale_starts_at        timestamp,
    sale_ends_at          timestamp,
    updated_at            timestamp,
    PRIMARY KEY (store_id, brand, sku)
);

DROP TABLE IF EXISTS catalog_demo.customers;

-- Table 4: One row per customer.
CREATE TABLE IF NOT EXISTS catalog_demo.customers (
    customer_id           uuid PRIMARY KEY,
    full_name             text,
    email                 text,
    phone                 text,
    city                  text,
    country_code          text,
    loyalty_points        int,
    created_at            timestamp
);

DROP TABLE IF EXISTS catalog_demo.orders;

-- Table 5: One laptop configuration per order.
-- Reuse customers.customer_id when inserting orders for the same customer.
CREATE TABLE IF NOT EXISTS catalog_demo.orders (
    order_id              uuid PRIMARY KEY,
    customer_id           uuid,
    product_id            uuid,
    store_id              int,
    quantity              int,
    unit_price_usd        decimal,
    order_status          text,
    ordered_at            timestamp,
    shipped_at            timestamp
);



