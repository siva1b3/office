# Node Exporter host metrics

Node Exporter exposes CPU, memory and filesystem metrics for a Linux host.
Use [cAdvisor](../cadvisor/README.md) for individual containers.

## Start

Start the [shared network](../network/README.md) first. This project shares
the host PID namespace and mounts the host root at `/host` read-only with
`rslave` propagation. Use a trusted Linux host with compatible mount propagation.

From `node-exporter/` run the commands below. The only optional setting is
`LOG_LEVEL`, which defaults to `info`. Copy `.env.example` to `.env` if
needed to adjust it.

```sh
docker compose config --quiet
docker compose up -d
docker compose ps
```

## Check the host metrics

[Prometheus](../prometheus/README.md) reads `http://node-exporter:9100/metrics`
over the bridge. Port 9100 has no host mapping. After a scrape, query

```promql
node_memory_MemAvailable_bytes{job="node-exporter"} / 1024 / 1024
```

The result is available memory in MiB. Network interface counters can reflect
the container network namespace because the service uses the shared bridge.

If the query is empty, check `up{job="node-exporter"}` and inspect
`docker compose logs --tail 80 node-exporter` for mount errors. Run
`docker compose down` to stop the exporter. Prometheus retains its previous samples.
