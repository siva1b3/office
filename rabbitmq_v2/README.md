# RabbitMQ V2

Run the commands below from `rabbitmq_v2/` on the Linux Docker host.
Docker Compose and the existing `office_network` bridge are enough.
RabbitMQ serves its own [Prometheus metrics](https://www.rabbitmq.com/docs/prometheus).
The read-only [plugin list](https://www.rabbitmq.com/docs/plugins) explicitly
enables both the management UI and the metrics endpoint.

V2 shares the original Compose project, container, hostname, ports and
`rabbitmq_data` volume. Run only one version at a time. If the original
is running, stop it with `docker compose down` in `../rabbitmq` first.
The original and V2 share data, so switching configurations does not undo
changes to queues, messages or users.

## Start

```sh
docker network inspect office_network --format '{{.Name}}'
```

If the network is missing, start the configured network project with
`docker compose -f ../network/docker-compose.yaml up -d`.

On a fresh checkout, create the ignored local configuration once.
Skip this if you already have a configured `.env`.

```sh
test -f .env || install -m 600 .env.example .env
nano .env
```

Set a unique `RABBITMQ_DEFAULT_PASS` before first startup. The initial
credentials apply only to an empty volume. An existing volume retains
its own credentials. Keep the default loopback binding for local tests.
Both published ports use unencrypted protocols. For direct access from
trusted machines only, set `RABBITMQ_BIND_IP` to the host's current
private IP and restrict inbound traffic.

```sh
docker compose config --quiet
docker compose up -d --wait --wait-timeout 120
docker compose ps
```

Expect `rabbitmq_container` to be healthy. If startup fails, inspect
`docker compose logs --tail=100 rabbitmq`.

## Test manually

Check both plugins and listeners. Look for running entries marked
`[E*]` for `rabbitmq_management` and `rabbitmq_prometheus`, and
listeners on 5672, 15672 and 15692.

```sh
docker compose exec rabbitmq rabbitmq-plugins list -e
docker compose exec rabbitmq rabbitmq-diagnostics -q listeners
```

Open [RabbitMQ management](http://127.0.0.1:15672/) and use the credentials
in the local `.env`. From a remote workstation, first run the following
in a separate terminal, replacing `HOST` with the SSH address.

```sh
ssh -N -L 15672:127.0.0.1:15672 ubuntu@HOST
```

To test the management API with the default username and binding, run
this on the Docker host. Curl prompts for the password. Expect JSON
containing the RabbitMQ version.

```sh
curl --noproxy '*' -fsS -u admin http://127.0.0.1:15672/api/overview
```

Port 15692 stays unpublished. Use the current bridge address for a
one-off check on the Linux Docker host. The address can change after
container recreation.

```sh
broker_ip=$(docker inspect -f '{{.NetworkSettings.Networks.office_network.IPAddress}}' rabbitmq_container)
curl --noproxy '*' -fsS "http://${broker_ip}:15692/metrics" | grep '^rabbitmq_' | sed -n '1,5p'
```

Expect lines starting with `rabbitmq_` and numeric values, even with
no messages. For future scrapes on `office_network`, use the stable
target `rabbitmq:15692` with path `/metrics`. AMQP clients on that
network use `rabbitmq:5672`. Keep the network limited to trusted containers.

## Stop or switch back

```sh
docker compose down
```

This keeps the named volume. Avoid `down -v` because it deletes the shared
data. To return to the original configuration, start the original project
from `../rabbitmq` with its own valid local environment and the existing
volume's credentials.
