# Shared Docker network

This project creates the `office_network` bridge and runs Nginx at
`http://nginx:80` inside the network. Docker also publishes HTTP on the host at
`http://<NGINX_BIND_IP>:<NGINX_HTTP_PORT>`.
Other Compose projects reference this network by its fixed name.

## Start

Run from this directory before starting other projects. On a fresh checkout,
copy `.env.example` to `.env` if it is missing. `NGINX_TAG` selects the
Nginx image tag and defaults to `1.30`.

```sh
docker compose config --quiet
docker compose up -d
docker network inspect office_network
```

Set `NGINX_BIND_IP` to the private IPv4 address assigned to the EC2 instance.
`NGINX_HTTP_PORT` defaults to 80. For browser access use the public IP over
HTTP and allow the host port from your client IP in the EC2 security group.

## Stop

Use `docker compose stop` to stop Nginx and keep the network.
To remove the network, run `docker compose down` in each connected
project first, then run it in this directory.
