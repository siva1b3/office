# Uptime Kuma service checks

Uptime Kuma runs HTTP and TCP checks from inside `office_network`. Its
SQLite database stores monitors, settings and history in `uptime_kuma_data`.

## Start and create the administrator

Start the [shared network](../network/README.md). In `uptime-kuma/` run
`test -f .env || cp .env.example .env`. Replace the template's private IP
with `UPTIME_KUMA_BIND_IP=127.0.0.1` for local access. The default port is 3001.
Compose ignores `ADMIN_USERNAME` and `ADMIN_PASSWORD`. Remove those example
lines from your local file and choose a unique password during setup.

```sh
docker compose config --quiet
docker compose up -d --wait
docker compose ps
```

Open [Uptime Kuma](http://127.0.0.1:3001/) locally. Use
[SSH forwarding](../network/README.md#open-a-remote-dashboard) on port 3001
for a remote host. Create the first administrator privately on a new volume.

## Add a monitor

Start the target project, choose **Add New Monitor**, select the type and
enter the address below. Save and wait for the first successful check.

| Project | Type | Target | What success means |
| --- | --- | --- | --- |
| [Prometheus](../prometheus/README.md) | HTTP | `http://prometheus:9090/-/ready` | Ready to serve queries |
| [Flower](../flower/README.md) | HTTP | `http://flower:5555/healthcheck` | Dashboard responds |
| [Cassandra](../cassandra/README.md) | TCP | Host `cassandra`, port `9042` | CQL port accepts connections |

A TCP check alone cannot verify a database query. If a monitor stays down,
check the target's status and network membership. Inside Kuma, `localhost`
refers to Kuma itself. For startup errors use `docker compose logs --tail 80 uptime-kuma`.

Run `docker compose down` to stop the service and keep the database.
