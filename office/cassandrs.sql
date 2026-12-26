DROP KEYSPACE IF EXISTS test_01;

CREATE KEYSPACE IF NOT EXISTS test_01
WITH replication = {
    'class': 'SimpleStrategy',
    'replication_factor': 1
};


-- Table A: Employee information
-- Single-column UUID primary key
DROP TABLE IF EXISTS test_01.table_a;

CREATE TABLE IF NOT EXISTS test_01.table_a (
    id uuid PRIMARY KEY,
    name text,
    age int,
    salary decimal,
    active boolean,
    created_at timestamp,
    email text,
    department text,
    employee_code bigint,
    experience smallint,
    performance_score float,
    joining_date date,
    shift_start time,
    updated_at timestamp,
    designation text
);


-- Table B: Regional measurements
-- Partition key with multiple clustering columns

DROP TABLE IF EXISTS test_01.table_b;

CREATE TABLE IF NOT EXISTS test_01.table_b (
    region_id int,
    category text,
    measurement float,
    quantity bigint,
    status boolean,
    recorded_date date,
    description text,
    unit_price decimal,
    total_value decimal,
    sample_count int,
    quality_grade smallint,
    accuracy float,
    recorded_time time,
    created_at timestamp,
    reference_id uuid,
    PRIMARY KEY (region_id, category, measurement)
);


-- Table C: Device telemetry
-- Composite partition key with clustering column

DROP TABLE IF EXISTS test_01.table_c;

CREATE TABLE IF NOT EXISTS test_01.table_c (
    device_id int,
    location text,
    recorded_at timestamp,
    temperature float,
    priority smallint,
    recorded_time time,
    device_name text,
    humidity float,
    pressure decimal,
    reading_count bigint,
    error_count int,
    operational boolean,
    installation_date date,
    session_id uuid,
    firmware_version text,
    PRIMARY KEY ((device_id, location), recorded_at)
);



DROP TABLE IF EXISTS test_01.table_d;

CREATE TABLE IF NOT EXISTS test_01.table_d (
    id uuid PRIMARY KEY,
    latitude text,
    longitude text
);

DROP TABLE IF EXISTS test_01.table_e;

CREATE TABLE IF NOT EXISTS test_01.table_e (
    id uuid PRIMARY KEY,
    source_location text,
    destination_location text
);










