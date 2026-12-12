# Filebeat POC

Filebeat reads Docker JSON logs from all containers on this host and ships
them to the existing Elasticsearch service. Logs can include secrets. Use
only test data and restrict access to trusted clients. This POC uses HTTP
without authentication.

## Start

From this folder, copy `.env.example` to `.env` if missing. Set
`FILEBEAT_BIND_IP` to a host IPv4 address and `ELASTICSEARCH_URL` to an
address reachable from the built-in Docker bridge. On Linux use the
Elasticsearch host's private IP and published port, for example
`http://172.31.41.52:9200`. Docker Desktop can use `host.docker.internal`.

Start Elasticsearch first, then run:

```sh
docker compose up -d --wait
docker compose exec filebeat filebeat test output --strict.perms=false
```

## View logs

- Open `http://<FILEBEAT_BIND_IP>:5066/stats` for JSON statistics.
- In Kibana on port 5601, use Discover with the `filebeat-*` data view.
  Create it with `@timestamp` as the time field if needed.

The input expects Docker's `json-file` driver under
`/var/lib/docker/containers`. Filebeat runs as root with read-only access
to that directory. Keep the mounted configuration file trusted. The first
start can ingest existing logs. The `filebeat_data` volume retains read
positions across `docker compose down`.
