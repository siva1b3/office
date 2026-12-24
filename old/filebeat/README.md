# Filebeat Docker log collection

Filebeat reads Docker JSON logs on this Linux host and sends them to
[Elasticsearch](../elasticsearch/README.md) over HTTPS. The first scan can
include old log entries from every matching container. Check for sensitive
content before enabling collection.

## Check prerequisites

1. Start the [shared network](../network/README.md) and Elasticsearch.
   Confirm that Kibana can query the cluster.
2. Run `docker info --format '{{.LoggingDriver}} {{.DockerRootDir}}'`.
   [filebeat.yml](filebeat.yml) expects `json-file` logs at
   `/var/lib/docker/containers/*/*-json.log`. Individual containers can
   override the default logging driver.
3. In `filebeat/` run `test -f .env || cp .env.example .env`.
   Keep `ELASTICSEARCH_URL=https://elasticsearch:9200` for this stack.
   Set `ELASTICSEARCH_API_KEY` to the Filebeat key in `id:api_key` form.
   The key needs permissions for Filebeat setup and publishing. The sample
   `poc-logs` writer in the Elasticsearch guide only covers that test index.

## Copy the CA and start

The CA must be a file before Compose creates the container. Repeat the
copy after a CA change and recreate Filebeat so it reads the new file.

```sh
docker compose -f ../elasticsearch/docker-compose.yaml cp elasticsearch:/usr/share/elasticsearch/config/certs/ca.crt ./ca.crt
docker compose config --quiet
docker compose up -d --wait
docker compose exec filebeat filebeat test output --strict.perms=false
```

The output test checks Elasticsearch connectivity. The container health check
only checks Filebeat's HTTP endpoint. Filebeat runs as root with read-only
access to Docker logs. Limit write access to the mounted configuration.

## Confirm ingestion

Open [Filebeat statistics](http://127.0.0.1:5066/stats) with the example
binding. In Kibana, create a `filebeat-*` data view with `@timestamp` as the
time field. Generate a log entry in an application and search for it in
**Discover** with a time range that includes the event.

| Symptom | Check |
| --- | --- |
| Missing mount source | Copy the current CA to `filebeat/ca.crt` before starting. |
| Certificate error | Confirm the CA and the hostname in `ELASTICSEARCH_URL` match this deployment. |
| Authentication or authorization error | Verify the key format and permissions for Filebeat's indices and setup operations. |
| No matching logs | Check the container's log driver and file path. The configured fingerprint needs at least 64 bytes. |

Run `docker compose logs --tail 80 filebeat` for publishing errors.
Use `docker compose down` to stop collection. The `filebeat_data` volume
retains read positions across restarts.
