# Uptime Kuma

Run from the `uptime-kuma` directory. If `.env` is missing, copy `.env.example`
to `.env`. Use the Docker host's private IP for trusted network access.
The template binds to localhost. Keep HTTP port 3001 on a trusted network.

```sh
docker compose up -d --wait
docker compose ps
```

Open `http://<UPTIME_KUMA_BIND_IP>:<UPTIME_KUMA_PORT>` and sign in.
This POC uses SQLite. On a new volume, create the first admin account privately.

For monitors on `office_network`, use service names and container ports.
For example, check `http://prometheus:9090/-/ready` or add a TCP monitor
for `cassandra` on port 9042. Update saved monitors in the web UI.

The image includes a health check. Run `docker compose logs -f uptime-kuma`
to inspect startup. Run `docker compose down` to stop the service and keep
the monitors, settings and history in `uptime_kuma_data`.

The current volume is initialized. Its initial login is recorded in the local
`.env` as `ADMIN_USERNAME` and `ADMIN_PASSWORD`. These are local notes only.
Change passwords in the web UI and remove or update the saved copy afterward.
