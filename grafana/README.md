# Grafana dashboards

Grafana serves HTTPS on port 3000. It provisions [Prometheus](../prometheus/README.md)
as the default data source from [prometheus.yaml](prometheus.yaml).
Start the [shared network](../network/README.md) and Prometheus first.

## Prepare the first login

1. In `grafana/` run `test -f .env || cp .env.example .env`.
2. Keep `GRAFANA_BIND_IP=127.0.0.1` and `GRAFANA_PORT=3000` for local use.
   Set `GRAFANA_ADMIN_PASSWORD` to a new value before the first start.
3. Follow the [TLS instructions](tls/README.md) to mount your own certificate
   and private key. **The key in the repository is public to anyone with
   repository access.** Replace it for your deployment before signing in.

```sh
docker compose config --quiet
docker compose up -d
docker compose ps
```

Open [Grafana](https://127.0.0.1:3000/) with the local settings. Verify
the certificate against the one you created, then sign in as `admin`.
The initial password applies only to an empty `grafana_data` volume.

## Check the data source

In **Explore**, select **Prometheus**, run `up` and inspect the job labels.
A value of 1 shows a successful scrape. To graph available host memory,
start [Node Exporter](../node-exporter/README.md) and query
`node_memory_MemAvailable_bytes / 1024 / 1024`. The result is in MiB.

| Symptom | Check |
| --- | --- |
| Grafana exits on startup | Read `docker compose logs --tail 80 grafana` and verify that the mounted key is readable by Grafana. |
| Certificate warning | Verify the issuer, expiry and address in the certificate. Use HTTPS. |
| Data source unreachable | Check Prometheus readiness and the internal URL `http://prometheus:9090`. |
| Data source fields are locked | Edit `prometheus.yaml` and recreate Grafana. Provisioning sets `editable: false`. |

Use `docker compose down` to stop Grafana. The named volume keeps dashboards
and account settings. Keep the local certificate files separately.
