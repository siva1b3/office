# Office Docker workspace

This repository contains 16 independent Docker Compose projects for local development.
Start the [shared network](network/README.md) once, then run the services you need.
Each project has its own configuration and lifecycle.

## First run

Use a Linux Docker host with the Compose plugin. Run these commands from the
repository root. They preserve any existing `.env`.

```sh
docker compose version
cd network
test -f .env || cp .env.example .env
```

Edit `network/.env` before starting. Set `NGINX_BIND_IP=127.0.0.1` for local
access. If port 80 is taken, set `NGINX_HTTP_PORT=8080`. Continue in `network/`.

```sh
docker compose config --quiet
docker compose up -d
docker network inspect office_network
cd ..
```

For a first dashboard, start [Prometheus](prometheus/README.md) from the repository root.

```sh
cd prometheus
test -f .env || cp .env.example .env
docker compose config --quiet
docker compose up -d
docker compose ps
```

With the example settings, open [Targets](http://127.0.0.1:9090/targets).
Prometheus scrapes itself. Other targets stay down until you start their projects.

## Choose a workflow

Read each linked guide before starting its project. Some templates contain
machine-specific IPs, blank fields or example passwords. Use an address assigned
to your host and generate your own credentials. Keep local secrets out of Git.

| Workflow | Start in this order | What to check |
| --- | --- | --- |
| Django API | [Python](python/README.md) → [Locust](locust/README.md) | Run Django manually and supply a Locust test file before generating traffic. |
| Celery monitoring | [RabbitMQ](rabbitmq/README.md) → your Celery worker → [Flower](flower/README.md) | Workers and Flower must use the same broker and virtual host. |
| Host and container metrics | [Node Exporter](node-exporter/README.md) + [cAdvisor](cadvisor/README.md) → [Prometheus](prometheus/README.md) → [Grafana](grafana/README.md) | Query `up` in Grafana. Prometheus also scrapes Flower. |
| Docker logs | [Elasticsearch and Kibana](elasticsearch/README.md) → [Filebeat](filebeat/README.md) | Verify the CA and API key, then search for `filebeat-*` in Discover. |
| Application traces | [Jaeger](jaeger/README.md) → instrumented application | Send a request and look up the service in Jaeger. |
| Storage | [Cassandra](cassandra/README.md) or [Hadoop HDFS](hadoop/README.md) | Run a CQL query or check the live DataNode count. |
| Operations | [Portainer](portainer/README.md) and [Uptime Kuma](uptime-kuma/README.md) | Create private admin accounts and configure monitors. |

## Connection reference

Containers on `office_network` use service names and container ports. On the
Docker host, use the published address shown by `docker compose ps` in that project.
Changing a published port usually leaves the internal address unchanged.

| Project | Inside Docker | Default host ports |
| --- | --- | --- |
| Network | `http://nginx:80` | 80 |
| Python | `http://python:8000` | 8000 |
| Locust | `http://locust:8089` | 8089 |
| RabbitMQ | `rabbitmq:5672`, `http://rabbitmq:15672` | 5672, 15672 |
| Flower | `http://flower:5555` | 5555 |
| Node Exporter | `http://node-exporter:9100/metrics` | Internal only |
| cAdvisor | `http://cadvisor:8080/metrics` | Internal only |
| Prometheus | `http://prometheus:9090` | 9090 |
| Grafana | `https://grafana:3000` | 3000 |
| Elasticsearch and Kibana | `https://elasticsearch:9200`, `https://kibana:5601` | 9200, 5601 |
| Filebeat | `http://filebeat:5066/stats` | 5066 |
| Jaeger | `http://jaeger:16686`, `jaeger:4317`, `http://jaeger:4318/v1/traces` | 16686, 4317, 4318 |
| Cassandra | `cassandra:9042`, `http://cassandra-web:8083`, `http://kassandra:8501` | 9042, 8083, 8501 |
| HDFS | `hdfs://namenode:8020`, `http://namenode:9870`, `http://datanode:9864` | 8020, 9870, 9864 |
| Portainer | `https://portainer:9443` | 9443 |
| Uptime Kuma | `http://uptime-kuma:3001` | 3001 |

Use only trusted containers on the bridge. They can reach each other's internal
ports even when host access is limited to localhost. For a remote server, see
[SSH forwarding](network/README.md#open-a-remote-dashboard).

## Diagnose and stop a project

Run commands in the affected project directory.

| Symptom or task | Action |
| --- | --- |
| Required variable missing | Compare `.env` with `.env.example`. Fill in blank values and run `docker compose config --quiet`. |
| Network missing | Start [network](network/README.md) on the same Docker host. |
| Cannot bind an address | Check the host IP and port in `.env`. Use `docker ps` to find published ports already in use. |
| Container exits or stays unhealthy | Run `docker compose ps -a` and `docker compose logs --tail 80`. Redact secrets before sharing logs. |
| Apply changed environment values | Run `docker compose up -d`. A restart alone keeps the original environment. |
| Pause and resume | Use `docker compose stop` and `docker compose start`. |
| Remove containers | Use `docker compose down`. Named volumes remain. Adding `-v` can permanently delete stored data. |

To remove the shared network, bring down its consumers first and the network project last.
