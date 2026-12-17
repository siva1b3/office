"""Open an unauthenticated PoC session without selecting a keyspace."""

import os
from contextlib import contextmanager

from cassandra.cluster import Cluster


@contextmanager
def open_session():
    hosts = os.getenv("CASSANDRA_HOSTS", "localhost").split(",")
    with Cluster(
        [host.strip() for host in hosts],
        port=int(os.getenv("CASSANDRA_PORT", "9042")),
    ) as cluster:
        yield cluster.connect()
