# Node Exporter

Run from this directory. Start `../network` first if `office_network` is missing.
On a fresh checkout, copy `.env.example` to `.env` and review the settings.

Uses the Linux host PID namespace and a read-only host filesystem mount. Query `node_memory_MemAvailable_bytes` in Prometheus. Network interface metrics can reflect the container network namespace.

```bash
docker compose config --quiet
docker compose up -d
docker compose ps
```

Internal endpoint at `http://node-exporter:9100/metrics`. No host port is published.

Stop with `docker compose down`. The shared network stays in place.
