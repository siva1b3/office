# Prometheus V2

Run from this folder with the shared Docker network up. On a fresh checkout
copy `.env.example` to `.env`. Use only one version of the project at a
time. The original and V2 use the same Compose project and data volume.

```sh
docker compose up -d --wait
docker compose ps
curl -fsS http://172.31.32.102:9090/-/ready
```

Allow 30 seconds and open [Targets](http://172.31.32.102:9090/targets).
Prometheus scrapes itself, RabbitMQ, cAdvisor and Node Exporter every
15 seconds over `office_network`. A stopped exporter shows as DOWN.
To populate the host and container dashboards, run these optional commands
on the trusted Docker host. cAdvisor mounts the Docker socket and host paths.

```sh
docker compose -f ../node-exporter/docker-compose.yaml up -d
docker compose -f ../cadvisor/docker-compose.yaml up -d
```

Query `up{job="rabbitmq"}` for 1 and `rabbitmq_queue_messages_ready`
for the current backlog. No host port for the RabbitMQ exporter is needed.
Restrict port 9090 to trusted clients. Prometheus uses HTTP without a login.

Use `docker compose down` to stop and retain data. Avoid `-v`.
To roll back, start the original project from `../prometheus` with its own
environment. The original job list will replace this one.
