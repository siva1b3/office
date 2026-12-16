# cAdvisor

Run from this directory. Start `../network` first if `office_network` is missing.
On a fresh checkout, copy `.env.example` to `.env` and review the settings.

Collects Docker metrics across networks. Requires Linux with Docker data under /var/lib/docker. The Docker and containerd sockets grant extensive host control even with a read-only mount. Use only on a trusted host. Query `container_memory_working_set_bytes` in Prometheus.

```bash
docker compose config --quiet
docker compose up -d
docker compose ps
```

Internal endpoint at `http://cadvisor:8080/metrics`. No host port is published.

Stop with `docker compose down`. The shared network stays in place.
