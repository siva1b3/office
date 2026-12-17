# Prometheus

Run from this directory. Start `../network` first if `office_network` is missing.
On a fresh checkout, copy `.env.example` to `.env` and review the settings.

Check /targets for prometheus, cadvisor, node-exporter and flower. Prometheus scrapes every 15 seconds and stores samples in a named volume.

```bash
docker compose config --quiet
docker compose up -d
docker compose ps
```

Open http://127.0.0.1:9090 on the host or use SSH forwarding.

Stop with `docker compose down`. The shared network stays in place.
