# office
all office

## Shared Docker network

Run these commands from the repository root before starting consumer projects.

```sh
docker compose -f network/docker-compose.yaml up -d
docker network inspect office_network
```

The network project creates `office_network`. All other projects use it
as their external default network. Start the projects you need with
`docker compose up -d` in each directory after configuring its `.env`.
This recreates containers whose network settings changed. Stop consumers
before removing the network project.

Containers use service names and container ports. Browser clients use
the host address and published ports. Keep the network limited to trusted
containers since they can reach internal ports even without host mappings.

| Service | Address inside office_network |
| --- | --- |
| RabbitMQ | `rabbitmq:5672` |
| Cassandra | `cassandra:9042` |
| HDFS / WebHDFS | `hdfs://namenode:8020`, `http://namenode:9870` |
| Elasticsearch | `https://elasticsearch:9200` |
| Jaeger OTLP HTTP | `http://jaeger:4318/v1/traces` |
| Prometheus | `http://prometheus:9090` |
| Exporters | `cadvisor:8080`, `node-exporter:9100` |

Use either the standalone Grafana and Prometheus projects or the combined
`monitoring/` project. They share the same service and container names.
