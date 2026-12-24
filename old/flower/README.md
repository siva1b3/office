# Flower for Celery

Flower displays worker availability, task states, retries and exceptions.
It needs a running [RabbitMQ broker](../rabbitmq/README.md) and a Celery
worker on the same virtual host. This project starts the dashboard only.

## Configure both required values

Start the [shared network](../network/README.md) and RabbitMQ. From `flower/`,
run `test -f .env || cp .env.example .env` and fill in the two blank fields.
Compose stops before startup if either value is empty.

| Setting | Value |
| --- | --- |
| `CELERY_BROKER_URL` | `amqp://USER:PASSWORD@rabbitmq:5672//` for the default virtual host. Substitute the worker's broker credentials and percent-encode special characters. |
| `FLOWER_BASIC_AUTH` | A separate dashboard login in `username:password` form. Use a unique password such as the output of `openssl rand -hex 24`. |
| `FLOWER_BIND_IP` | `127.0.0.1` for local access |
| `FLOWER_PORT` | 5555 by default |

```sh
docker compose config --quiet
docker compose up -d --wait
docker compose ps
docker compose logs --tail 30 flower
```

Open [Flower](http://127.0.0.1:5555/) with the local settings and use the
dashboard login. For a remote host, use [SSH forwarding](../network/README.md#open-a-remote-dashboard)
on port 5555. Keep the dashboard private because task details can contain input data.

## Check each connection

| Check | Expected result | If it fails |
| --- | --- | --- |
| Container | Healthy | Inspect the HTTP server logs and port binding. |
| Broker | Logs show a connection to RabbitMQ | Check the URL, credentials and virtual host. |
| Workers | **Workers** lists a running Celery worker | Start the worker with `-E` and verify its broker URL. |
| Tasks | A task submitted by your application appears in **Tasks** | Confirm the worker consumes the queue and emits events. Open the task ID to inspect retries or errors. |
| Metrics | `up{job="flower"}` returns 1 in [Prometheus](../prometheus/README.md) | Check the target `http://flower:5555/metrics` on the shared network. |

The HTTP health check can pass while the worker list is empty. Metrics and
health endpoints allow unauthenticated requests. Task history lives in
memory and clears on restart. Use `docker compose down` to remove Flower.
