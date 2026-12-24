# Portainer Community Edition

Portainer manages the local Docker engine through `/var/run/docker.sock`.
An administrator can create containers and mount host files. Keep the setup
page and dashboard accessible only to trusted administrators.

## Start privately

Start the [shared network](../network/README.md). In `portainer/` run
`test -f .env || cp .env.example .env`. Replace the example private IP with
`PORTAINER_BIND_IP=127.0.0.1` for local use. The HTTPS port defaults to 9443.

The template's `ADMIN_USERNAME` and `ADMIN_PASSWORD` fields are unused by
Compose. Remove those lines from your local file and choose a unique password
in the setup UI.

```sh
docker compose config --quiet
docker compose up -d
docker compose ps
docker compose logs --tail 60 portainer
```

## Set up and verify access

1. Open [Portainer](https://127.0.0.1:9443/) locally or use
   [SSH forwarding](../network/README.md#open-a-remote-dashboard) on port 9443.
   HTTP is disabled. Verify the self-signed certificate before signing in.
2. On a fresh volume, create the initial administrator. If prompted for a
   setup token, retrieve it privately from the startup logs.
3. Select the local Docker environment. Compare the running containers
   shown in Portainer with `docker ps` on the host.

If the setup window expires, run `docker compose restart portainer` and reload.
If the local environment is unavailable, check that the host's Docker socket
exists at the mounted path. This deployment uses a direct socket connection.

Use `docker compose down` to remove the container. Accounts and settings
remain in `portainer_data`. Change an existing password in the UI.
