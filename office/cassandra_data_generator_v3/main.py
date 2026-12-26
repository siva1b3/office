from cassandra_client.health_monitor import is_healthy
from cassandra_client.lifecycle_manager import get_session
from data_generation.generation_manager import run_generation


if __name__ == "__main__":
    session = get_session()
    if not is_healthy(session):
        raise SystemExit("Cassandra is unavailable")
    run_generation(session)
