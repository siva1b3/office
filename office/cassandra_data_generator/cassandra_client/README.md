# Cassandra client

`CassandraClient` owns a driver session. `HealthMonitor` runs a query on that session at startup and periodically in a background thread. Install cassandra-driver.

The following example requires two settings dictionaries from your application. It connects to the configured server and reads its release version.

```python
from cassandra_client import CassandraClient, HealthMonitor

def check_connection(connection_settings, health_settings):
    with CassandraClient(connection_settings) as session:
        with HealthMonitor(session, health_settings) as monitor:
            monitor.require_healthy()
            return monitor.status
```

The first dictionary uses the keys under `cassandra` in [config.yaml](../config.yaml). The second supplies `interval` and `timeout` in seconds. Both classes accept optional structured loggers.

- [cassandra_client.py](cassandra_client.py) exposes connect, close and the context manager.
- [lifecycle_manager.py](lifecycle_manager.py) owns cluster construction, startup retry limits, driver reconnection policy and shutdown.
- [health_monitor.py](health_monitor.py) runs probes, caches status and joins the monitor thread on exit.
- [exceptions.py](exceptions.py) defines HealthCheckError.

Keep the monitor inside the client context so it stops first. A failed initial probe prevents execution. A later unhealthy status stops the next batch. A successful health check alone cannot establish write permissions.
