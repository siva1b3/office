# RabbitMQ for local development

Run these commands from the `rabbitmq` directory with Docker Compose installed.

## Start RabbitMQ

If `.env` is missing, copy `.env.example` to `.env` and set
`RABBITMQ_DEFAULT_PASS` before the first start. Keep the password private.
Git ignores `.env`.

```sh
docker compose up -d --wait
```

Set `RABBITMQ_BIND_IP` in `.env` to an IP assigned to the Docker host.
Applications on `office_network` connect to `rabbitmq:5672`. Use
`127.0.0.1` for host-only access to the published ports or the host's
private IP for network clients. Both ports use plain TCP without TLS,
so restrict access to trusted clients.

| Service | Address using values from `.env` | Default port |
| --- | --- | --- |
| Management console | `http://<RABBITMQ_BIND_IP>:<MANAGEMENT_PORT>` | 15672 |
| AMQP | `<RABBITMQ_BIND_IP>:<AMQP_PORT>` | 5672 |

Use `RABBITMQ_DEFAULT_USER` and `RABBITMQ_DEFAULT_PASS` from `.env` for
both services. The default AMQP virtual host is `/`.

## Manage the service

```sh
docker compose ps
docker compose logs -f rabbitmq
docker compose down
```

The named volume `rabbitmq_data` persists across `docker compose down`.
RabbitMQ uses the default credentials only when initializing an empty volume.
To change an existing user's password, use the management console and update
your local credentials to match.
