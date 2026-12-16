# Nginx V2 gateway

Run from this folder. The current host has a local environment and test
certificate. For a fresh checkout use the setup below first.

```sh
docker compose up -d --wait
docker compose exec nginx nginx -t
curl -fsS http://172.31.32.102:8881/healthz
curl --cacert tls/server.crt -fsS https://172.31.32.102:8443/healthz
```

This replaces the original Nginx container in place, briefly interrupting
HTTP service. It preserves the shared bridge. **Do not bring down the network
project while other stacks use it.** To roll back, run
`docker compose -f ../network/docker-compose.yaml up -d` with the
original project's environment. Use `docker compose stop nginx` to
stop only the gateway.

HTTP redirects to HTTPS except for `/healthz`. Both checks should return
`ok`. The health check measures Nginx itself. A missing backend gives 503
when requested. The root of the HTTPS site returns a gateway greeting.

| Incoming path | Default destination |
| --- | --- |
| /api/backend-1/orders | http://backend-1:8000/api/orders |
| /api/backend-2/orders | http://backend-2:8000/api/orders |
| /api/backend-3/orders | http://backend-3:8000/api/orders |

Use `BACKEND_1`, `BACKEND_2`, `BACKEND_3` in `.env` for the actual
Docker service names and ports when available. Run Compose up again after
changing them. Docker DNS resolves addresses on demand and Nginx can use
multiple addresses for replicas. Each backend serves a separate route.
No application containers are required for startup.

The HTTPS server limits each source IP to 10 requests per second with a
burst of 20 and returns 429 above that. It forwards a generated request
ID and records JSON access logs without query strings. Inspect them with
`docker compose logs -f nginx`. Use a trusted network. The gateway does
not authenticate users.

## Fresh checkout or TLS renewal

```sh
test -f .env || cp .env.example .env
mkdir -p tls
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 90 -subj '/CN=nginx' -addext 'subjectAltName=IP:172.31.32.102,DNS:nginx' -keyout tls/server.key -out tls/server.crt
chmod 600 tls/server.key
```

Replace the IP in both the certificate and environment if the host changes.
Restart Nginx after renewal. Use a trusted certificate for production.
