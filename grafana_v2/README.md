# Grafana V2

Run from this folder after Prometheus V2. The current host has a generated
password and a self-signed test certificate in Git-ignored files. Follow
the setup below first on another machine.

```sh
docker compose up -d --wait
docker compose ps
curl --cacert tls/server.crt -fsS https://172.31.32.102:3000/api/health
```

Open [Grafana](https://172.31.32.102:3000) using HTTPS. Verify the
certificate fingerprint with `openssl x509 -in tls/server.crt -noout -fingerprint -sha256`.
Sign in as `admin`. On an empty volume, the password comes from
`GRAFANA_ADMIN_PASSWORD` in `.env`. Existing volumes retain their credentials.

Under **Dashboards → Office** open RabbitMQ, Prometheus, Linux host or
Docker containers. The last two need Node Exporter and cAdvisor respectively.
For a connectivity check, use Explore and query `up{job="rabbitmq"}`.
Rate panels need multiple samples.

**Alerting → Alert rules** contains three rules evaluated once per minute.
A failed RabbitMQ scrape for 2 minutes, over 1000 ready messages for
5 minutes, or a backlog without any consumers for 3 minutes triggers an
alert. These rules use broker-wide totals. To send external notifications,
add and test a contact point in Grafana and route `service=rabbitmq`
to it in notification policies. No external recipient is configured here.

Run `docker compose logs --tail=100 grafana` to troubleshoot.
Use `docker compose down` to stop while retaining data. Avoid `-v`.
The original project shares this volume. Switching back to its Compose
file does not undo dashboards or rules already persisted in Grafana.

## Fresh checkout or TLS renewal

On first setup copy `.env.example` to `.env`, restrict it with
`chmod 600 .env` and set a random password before starting.

```sh
mkdir -p tls
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 90 -subj '/CN=grafana' -addext 'subjectAltName=IP:172.31.32.102,DNS:grafana' -keyout tls/server.key -out tls/server.crt
sudo chgrp 0 tls/server.key
chmod 640 tls/server.key
```

Restart Grafana after renewal. Use a trusted certificate for production.
