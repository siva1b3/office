from cassandra_client.lifecycle_manager import get_session
from cassandra_client.health_monitor import is_healthy
from cassandra_client.schema_inspector import get_schema


if __name__ == "__main__":
    session = get_session()

    if is_healthy(session):
        df = get_schema(session, "test_01", "table_a")
        print(df.to_string(index=False))
    else:
        raise SystemExit("Cassandra is unavailable")
