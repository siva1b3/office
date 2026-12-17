# Step 8 — Flower

Flower monitors Celery workers and tasks through RabbitMQ. Start the
[shared network](../network/) and [RabbitMQ](../rabbitmq/) first.

From this directory, copy `.env.example` to `.env` and set both values.

- Set `CELERY_BROKER_URL` to the same broker and virtual host as the
  workers. For the default virtual host, use
  `amqp://USER:PASSWORD@rabbitmq:5672//`. URL-encode special characters
  in the username and password.
- Set `FLOWER_BASIC_AUTH` to a separate `username:password` for the dashboard.
  Keep the default localhost binding and use SSH forwarding for remote access.

```sh
docker compose config --quiet
docker compose up -d
docker compose ps
```

Open [Flower](http://127.0.0.1:5555/) and sign in. Check Workers for
connected workers and Tasks for task states, retries and failure details.
Start workers with `-E` to emit events immediately. Task history is in
memory and resets when Flower restarts.

The health check tests Flower's HTTP server. Verify broker connectivity
separately in `docker compose logs flower` and check the Workers tab.

[Prometheus](../prometheus/) scrapes `http://flower:5555/metrics` every
15 seconds. Restart an already running Prometheus to load the new job.
Check `up{job="flower"}` for a value of 1. The metrics and health endpoints
allow unauthenticated requests, so keep the shared network trusted.

Run `docker compose down` to stop Flower.
