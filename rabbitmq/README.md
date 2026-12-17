# RabbitMQ message broker

RabbitMQ carries messages between application producers and Celery workers.
[Flower](../flower/README.md) connects to the same broker to monitor events.

## Configure and start

Start the [shared network](../network/README.md). From `rabbitmq/` run
`test -f .env || cp .env.example .env`. Review all values before the first start.

| Setting | What to use |
| --- | --- |
| `RABBITMQ_DEFAULT_USER` | Your initial broker username |
| `RABBITMQ_DEFAULT_PASS` | A unique password. Generate one with `openssl rand -hex 24`. |
| `RABBITMQ_BIND_IP` | `127.0.0.1` for local access. Replace the template's example IP. |
| `AMQP_PORT` | 5672 for host applications |
| `MANAGEMENT_PORT` | 15672 for the management UI |

Both published ports use unencrypted connections. Keep them private.

```sh
docker compose config --quiet
docker compose up -d --wait
docker compose exec rabbitmq rabbitmq-diagnostics -q ping
docker compose exec rabbitmq rabbitmqctl list_queues name messages consumers
```

A successful ping confirms the broker responds. An empty queue list is
normal before clients connect. With the local settings, sign in to the
[management console](http://127.0.0.1:15672/) and check **Connections**.

## Connect Celery and Flower

Use `amqp://USER:PASSWORD@rabbitmq:5672//` on `office_network`. Replace
both placeholders and percent-encode special characters in the credentials.
The trailing `//` selects the default virtual host, `/`. A host application
uses the published address and `AMQP_PORT` instead.

## Recover access and stop

The default account settings apply when RabbitMQ initializes an empty
`rabbitmq_data` volume. If login fails after editing `.env`, verify the
existing account. Change its password through the management console,
then update clients and recreate their containers with `docker compose up -d`.

For startup errors, inspect `docker compose logs --tail 80 rabbitmq`.
Stop clients first, then use `docker compose down` here to keep broker data.
