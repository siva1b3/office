# Shared Docker network and Nginx

This project owns the `office_network` bridge used by the other
[Office projects](../README.md). Nginx serves its default page at
`http://nginx:80` on the bridge. Each dashboard has its own published port.

## Create the bridge

From `network/`, run `test -f .env || cp .env.example .env`. Edit the file
before starting. The template contains a private IP from another installation.

| Setting | Local example | Purpose |
| --- | --- | --- |
| `NGINX_BIND_IP` | `127.0.0.1` | Host interface for HTTP |
| `NGINX_HTTP_PORT` | `80` | Published port. Use 8080 if 80 is busy. |
| `NGINX_TAG` | `1.30` | Nginx image tag |

```sh
docker compose config --quiet
docker compose up -d
docker compose ps
docker network inspect office_network --format '{{range .Containers}}{{println .Name}}{{end}}'
```

Look for `nginx_container` in the output. With the local example, open
[the Nginx page](http://127.0.0.1/) to verify HTTP. Repeat the inspect
command after starting another project to confirm both containers joined.

## Open a remote dashboard

For a service published on the server's loopback address, run this on your
workstation. Replace the login and host with your SSH destination.

```sh
ssh -N -L 9090:127.0.0.1:9090 ubuntu@YOUR_SERVER
```

Keep the terminal open and visit [Prometheus](http://127.0.0.1:9090/).
The first port is local. The last port is the server's published port.
If the service binds to a private IP, use that IP in the middle of the
forwarding rule. End the tunnel with Ctrl+C.

## Troubleshoot and stop

- If Docker reports an unavailable address, check `ip -4 addr` on the host
  and correct `NGINX_BIND_IP`.
- If a consumer cannot find the network, check `docker context show` in
  both shells and confirm the bridge exists on that Docker engine.
- Use `docker compose stop` to pause Nginx while retaining the bridge.
  To remove the bridge, run `docker compose down` in each connected project
  first, then run it here.
