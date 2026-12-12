# Portainer Community Edition

Portainer manages this Docker host through `/var/run/docker.sock`. Its administrators
can control the host's containers and mount host files. Restrict access to
trusted administrator IPs before starting, including in the EC2 security group.
Keep the initial setup page private.

Run from the `portainer` directory. If `.env` is missing, copy `.env.example`
to `.env`. The template binds to localhost. For trusted network access, set
`PORTAINER_BIND_IP` to the Docker host's private IP.

```sh
docker compose up -d
docker compose ps
```

Open `https://<PORTAINER_BIND_IP>:<PORTAINER_HTTPS_PORT>` and sign in.
On a new volume, use the setup token from the Portainer startup logs to
create the first administrator account privately. Portainer generates a self-signed
certificate on first startup, so a browser may show a trust warning.
If initial setup times out, run `docker compose restart portainer` and reload.

Only HTTPS port 9443 is published by default. The local Docker environment
uses the socket mount. No separate agent is required.

Use `docker compose logs -f portainer` for troubleshooting. Run
`docker compose down` to stop Portainer and keep its settings in `portainer_data`.

The current volume is initialized. Its initial login is recorded in the local
`.env` as `ADMIN_USERNAME` and `ADMIN_PASSWORD`. These are local notes only.
Change passwords in the web UI and remove or update the saved copy afterward.
