# Prometheus metrics

Prometheus scrapes four targets every 15 seconds according to
[prometheus.yml](prometheus.yml). It can start before the other projects.

## Start and verify

Start the [shared network](../network/README.md). In `prometheus/` keep
the example loopback address for local access. Set both `PROMETHEUS_BIND_IP`
and `PROMETHEUS_PORT` if creating your own configuration.

```sh
test -f .env || cp .env.example .env
docker compose config --quiet
docker compose up -d
docker compose ps
```

With the example values, check [readiness](http://127.0.0.1:9090/-/ready),
then open [Targets](http://127.0.0.1:9090/targets). For a remote host use
[SSH forwarding](../network/README.md#open-a-remote-dashboard).

| Job | Internal endpoint | Measures |
| --- | --- | --- |
| `prometheus` | `http://prometheus:9090/metrics` | Prometheus itself |
| [cadvisor](../cadvisor/README.md) | `http://cadvisor:8080/metrics` | Container resource use |
| [node-exporter](../node-exporter/README.md) | `http://node-exporter:9100/metrics` | Linux host resources |
| [flower](../flower/README.md) | `http://flower:5555/metrics` | Celery events observed by Flower |

Run `up` in the query UI or [Grafana Explore](../grafana/README.md).
A value of 1 means the latest scrape succeeded. Use `up == 0` to list failed
scrapes. For a down target, read its last error on **Targets** and check
whether the linked project is running on `office_network`.

## Apply changes and retain samples

After editing the scrape configuration, validate it before restarting.
From this directory on Linux, run

```sh
docker run --rm --entrypoint /bin/promtool \
  -v "$PWD/prometheus.yml:/tmp/prometheus.yml:ro" \
  prom/prometheus:v3.17.0 check config /tmp/prometheus.yml
```

If validation succeeds, run `docker compose up -d --force-recreate` and
recheck **Targets** after one interval. Use `docker compose logs --tail 80`
for startup errors. `docker compose down` keeps samples in the Compose
`prometheus_data` volume.
