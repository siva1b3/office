# Grafana and Prometheus POC

Prometheus scrapes its own metrics every 15 seconds. Grafana shows Prometheus
CPU usage, memory, active time series and samples per scrape.

## Start

Use Docker Engine on Linux or Docker Desktop with Linux containers on Windows.
From this folder, copy `.env.example` to `.env` if missing. Set
`MONITORING_BIND_IP` to the machine's private IPv4 address and choose a
`GRAFANA_ADMIN_PASSWORD` for the first start.

Both services use `network_mode: bridge`. Grafana connects to Prometheus
through the published port. Leave `MONITORING_HOST` empty to use the bind IP
on Linux. On Docker Desktop, set it to `host.docker.internal`.

```sh
docker compose up -d --wait
docker compose ps
```

| Service | Default address |
| --- | --- |
| Grafana dashboard | `http://<MONITORING_BIND_IP>:3000/d/prometheus-overview` |
| Prometheus | `http://<MONITORING_BIND_IP>:9090` |

Sign in to Grafana as `admin` with the password set on the first start.
Allow a minute for the charts to fill. Use a trusted network because both
services use HTTP and Prometheus has no login.

Run `docker compose down` to stop both services and retain the
`grafana_data` and `prometheus_data` volumes.
