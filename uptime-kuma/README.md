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

To monitor services on this Docker host, use its private IP and published
ports. For example, add an HTTP monitor for `http://<host-ip>:5601/api/status`
or a TCP monitor for Cassandra on port 9042. Inside Kuma, localhost refers
to the Kuma container itself.

The image includes a health check. Run `docker compose logs -f uptime-kuma`
to inspect startup. Run `docker compose down` to stop the service and keep
the monitors, settings and history in `uptime_kuma_data`.

The current volume is initialized. Its initial login is recorded in the local
`.env` as `ADMIN_USERNAME` and `ADMIN_PASSWORD`. These are local notes only.
Change passwords in the web UI and remove or update the saved copy afterward.
