# Elasticsearch and Kibana POC

This two-container setup uses HTTP without login or TLS. Anyone who can
reach the ports can read, change or delete data. Use an isolated network
and disposable data only.

From this folder, copy `.env.example` to `.env` if missing. Set `ELASTIC_BIND_IP`
to a private IPv4 address assigned to the Docker host and reachable from Kibana.

```sh
docker compose up -d --wait --wait-timeout 300
docker compose ps
```

- Kibana dashboard — `http://<ELASTIC_BIND_IP>:5601`
- Elasticsearch API — `http://<ELASTIC_BIND_IP>:9200`

Both services use Docker’s built-in bridge. Kibana connects to the host’s
published Elasticsearch IP and port. Using `127.0.0.1` here would send Kibana
back to its own container. Wait until both services show `healthy` before
opening the dashboard.

Run `docker compose down` to stop both and keep the data volumes.
