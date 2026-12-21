# Uptime Kuma service checks

Uptime Kuma runs HTTP and TCP checks from inside `office_network`. Its
SQLite database stores monitors, settings and history in `uptime_kuma_data`.

## Start and create the administrator

Start the [shared network](../network/README.md). In `uptime-kuma/` run
`test -f .env || cp .env.example .env`. Replace the template's private IP
with `UPTIME_KUMA_BIND_IP=127.0.0.1` for local access. The default port is 3001.
Compose ignores `ADMIN_USERNAME` and `ADMIN_PASSWORD`. These optional fields
are used by the automation scripts only. They do not set or reset your
Kuma account password. Remove example credentials before setup.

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

## Interactive monitor setup

Run one of these commands from the repository root in a terminal with Docker access.

```bash
./uptime-kuma/automation/01-nginx.sh
./uptime-kuma/automation/02-cassandra-db.sh
./uptime-kuma/automation/03-cassandra-web.sh
./uptime-kuma/automation/04-kassandra.sh
./uptime-kuma/automation/05-rabbitmq.sh
./uptime-kuma/automation/06-rabbitmq-management.sh
./uptime-kuma/automation/run-all.sh
```

The scripts find one running Kuma container by its Compose service label
(`KUMA_SERVICE`, default `uptime-kuma`). They use the Socket.IO client bundled
with Kuma 2.5.12. For automatic login, put your existing Kuma credentials in
`uptime-kuma/.env` as `ADMIN_USERNAME=...` and `ADMIN_PASSWORD=...` on
separate lines. Single-quote values containing `#`. Keep the file private
with `chmod 600 uptime-kuma/.env` from the repository root. Missing fields
and any required two-factor code are prompted interactively.

1. Running `run-all.sh` authorizes creation of all missing monitors for reachable
   targets at 60-second intervals. Individual modules ask you to type `create`
   (any capitalization) or press Enter to skip. Both modes reuse matching monitors.
2. Choose an existing status page by slug or press Enter to stop. Select
   monitor IDs and enter a group name. An exact match uses the existing group.
3. Check the preview and type the slug again to publish. Enter cancels this
   step and keeps monitors you already created. New entries hide target URLs.
   Avoid concurrent page edits because Kuma saves the entire group list.

To add existing monitors without checking targets, run `./uptime-kuma/add-to-page.sh`.
Create the status page in Kuma first. Repeat for additional groups or pages.

### Service names

Kuma must share a Docker network with the targets. Use internal ports.

| Variable | Default target |
| --- | --- |
| `NGINX_SERVICE` | `http://nginx:80/` |
| `CASSANDRA_SERVICE` | `cassandra:9042` (TCP) |
| `CASSANDRA_WEB_SERVICE` | `http://cassandra-web:8083/` |
| `KASSANDRA_SERVICE` | `http://kassandra:8501/api/health` |
| `RABBITMQ_SERVICE` | `rabbitmq:5672` (AMQP over TCP) |
| `RABBITMQ_SERVICE` | `http://rabbitmq:15672/` (management UI) |

TCP checks verify connectivity only. They do not run CQL queries or publish AMQP messages. Override names for one run with

```bash
NGINX_SERVICE=web CASSANDRA_SERVICE=db ./uptime-kuma/automation/run-all.sh
```

For persistent changes edit the module defaults. If an existing monitor has
the same name and a different target, review and update it in Kuma before
rerunning. To add a module, copy a numbered script to a new two-digit prefix,
change its variable and target line, and keep it executable. The runner loads
all numbered scripts in filename order. Each target takes a display name,
check type (`http` or `port`), Compose service name and internal port.
HTTP targets accept an optional path beginning with `/` after the port.

## Publish Office Services

Run `./uptime-kuma/automation/create-status-page.sh` from the repository root.
It runs all numbered modules in batch mode, then previews the six monitors
grouped under Nginx, Cassandra and RabbitMQ. Type `PUBLISH` to create the
public page at `/status/office` with URLs and tags hidden. Enter cancels
publication and keeps the monitors. The script leaves populated pages alone.
Edit the service list in `common.js` to include new modules in this preview.
