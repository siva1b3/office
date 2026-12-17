# cAdvisor container metrics

cAdvisor collects resource usage for Docker containers on this Linux host,
including containers on other networks. For machine-wide metrics, see
[Node Exporter](../node-exporter/README.md).

## Check the host and start

Start the [shared network](../network/README.md). From `cadvisor/` check
the Docker data directory with `docker info --format '{{.DockerRootDir}}'`.
The [mounts](docker-compose.yaml) assume `/var/lib/docker` and access to
the host cgroup namespace, filesystem, Docker socket and containerd socket.
Use a trusted host. Read-only socket mounts still allow powerful API calls.

The default sampling interval is 10 seconds. To change it, copy
`.env.example` to `.env` if missing and edit `HOUSEKEEPING_INTERVAL`.

```sh
docker compose config --quiet
docker compose up -d
docker compose ps
```

## Verify collection

[Prometheus](../prometheus/README.md) scrapes `http://cadvisor:8080/metrics`
on the bridge every 15 seconds. No host port is published. Try these queries
after the first scrape.

| PromQL | Expected result |
| --- | --- |
| `up{job="cadvisor"}` | 1 when the scrape succeeds |
| `container_memory_working_set_bytes{job="cadvisor"}` | Working memory in bytes per reported series |

If the target is up but containers are missing, check the Docker data path
and socket mounts. Read `docker compose logs --tail 80 cadvisor` for errors.
Run `docker compose down` to stop collection. Historical samples remain in Prometheus.
