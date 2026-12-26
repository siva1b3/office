# Cassandra POC — Direct component services

Four independent OOP components: LoggingManager,
CassandraLifecycleManager, CassandraHealthMonitor, CassandraSchemaInspector.

## Setup

Inside the existing Python container, install PyYAML, which was not
present in the supplied pip list:

    pip install PyYAML==6.0.3

For an offline container use a compatible local wheel with pip --no-index.
For a fresh compatible environment use requirements.txt.

Set the Docker service name or host IP and port in config.yaml.
The POC assumes Cassandra 3.x or newer and no authentication or TLS.
Optionally set CASSANDRA_CONFIG to use a different configuration file.

## Run

    python main.py

Change the keyspace and table name directly in main.py. The lifecycle
manager does not select a default keyspace.

The entry point does only three things:
1. get_session(): obtain the shared session.
2. is_healthy(session): get the health boolean.
3. get_schema(session, keyspace, table): retrieve and print a DataFrame.

## Service contracts

- **get_session():** creates the process's shared session on its first call.
  Initial connection attempts are bounded and synchronous. After connection
  succeeds, the driver's reconnection policy handles node outages.
- **is_healthy(session):** performs an immediate health check on the first call,
  then starts an independent monitor that polls on the configured interval.
  Subsequent calls return the latest cached boolean. This convenience API is
  designed for one session per process. A passing query does not prove every
  Cassandra node or replica is healthy.
- **get_schema(session, keyspace, table):** uses the provided session to query
  system_schema.columns, without reading application table rows. Primary
  key positions are zero-based; non-key positions are normally -1.
- **LoggingManager:** configures Rich or JSON logging on the first service use.
  Logs go to stderr, DataFrames to stdout. Set logging.format to json for log
  collectors.

No connection, logging configuration or thread starts on module import.
Shared YAML loading lives in cassandra_client/__init__.py, without a new
services layer. Each class can still be instantiated directly for dependency
injection and testing.

The example is intentionally one-shot: it prints the schema and exits.
In a long-lived consumer the monitor keeps polling while the process runs.
Normal Python exit runs registered cleanup callbacks in reverse order, so
the monitor stops before the lifecycle manager closes the cluster.
There is no SIGTERM handler in this minimal POC; a production service should
own explicit process shutdown and call monitor.stop() and lifecycle.shutdown()
in that order.

## Test

    python -m unittest discover -s tests -v

Unit tests use mocked Cassandra sessions. Live integration testing,
authentication, TLS, full-cluster health, and production shutdown
orchestration are outside this POC.
