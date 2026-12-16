# Grafana

Run from this directory. Start `../network` first if `office_network` is missing.
On a fresh checkout, copy `.env.example` to `.env` and review the settings.

Before starting, provide tls/server.crt and tls/server.key. For a 90-day test certificate on Ubuntu, set PUBLIC_IP to the browser address and GRAFANA_BIND_IP in .env to the private host address. Regenerate after an address change or expiry and restart Grafana.

```bash
mkdir -p tls
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 90 -subj "/CN=${PUBLIC_IP:?Set PUBLIC_IP}" -addext "subjectAltName=IP:$PUBLIC_IP,IP:$(sed -n 's/^GRAFANA_BIND_IP=//p' .env),DNS:grafana" -keyout tls/server.key -out tls/server.crt
sudo chgrp 0 tls/server.key
chmod 640 tls/server.key
```

Set GRAFANA_ADMIN_PASSWORD before the first start. Sign in as admin and query `up` in Explore using the provisioned Prometheus data source. The initial password applies only to an empty data volume.

```bash
docker compose config --quiet
docker compose up -d
docker compose ps
```

Open HTTPS on port 3000 using the certificate address. Avoid running the combined monitoring stack on the same ports.

Stop with `docker compose down`. The shared network stays in place.
