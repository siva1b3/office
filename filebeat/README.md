# Filebeat POC

Filebeat reads Docker JSON logs from all containers on this host and ships
them to the existing Elasticsearch service. Logs can include secrets. Use
only test data and restrict access to trusted clients.

## Start

Start the Elasticsearch project on `office_network`. Copy `.env.example` to
`.env` in this folder and set `ELASTICSEARCH_API_KEY` to a Filebeat API key
in `id:api_key` form with permissions for setup and publishing. Filebeat
connects to `https://elasticsearch:9200`. Copy the public CA from the
running service before startup and repeat after CA rotation.

```sh
docker compose -f ../elasticsearch/docker-compose.yaml cp elasticsearch:/usr/share/elasticsearch/config/certs/ca.crt ./ca.crt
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
