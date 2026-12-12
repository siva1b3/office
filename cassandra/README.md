# Cassandra POC

One Apache Cassandra node serves both web clients. This setup has no login
or TLS. Anyone who can reach the ports may read or change data. Limit access
to trusted client IPs and use disposable data only.

## Start

From this directory, copy `.env.example` to `.env` if missing. Set `CASSANDRA_BIND_IP` to the Docker host's private IPv4 address.
Use an address reachable from the containers. Loopback points to each container itself.

```sh
docker compose up -d --wait --wait-timeout 240
docker compose ps
```

| Service | Default address | How to connect |
| --- | --- | --- |
| Cassandra | `<CASSANDRA_BIND_IP>:9042` | CQL client such as cqlsh |
| Cassandra Web | `http://<CASSANDRA_BIND_IP>:8083` | Open in a browser |
| Kassandra | `http://<CASSANDRA_BIND_IP>:8501` | Open in a browser and create a connection |

Cassandra Web connects automatically. In Kassandra, add a profile called
`POC` with host `<CASSANDRA_BIND_IP>`, port `9042` and local datacenter `datacenter1`.
Leave the username and password blank and SSL off. Save and connect.

The containers use Docker's built-in bridge. Both clients connect through
the host's private IP and published CQL port. If you change `CASSANDRA_PORT`,
also update your Kassandra profile.

## Check and stop

```sh
docker compose exec cassandra cqlsh -e "SELECT cluster_name, data_center, release_version FROM system.local;"
docker compose down
```

Stopping with `docker compose down` preserves Cassandra data in
`cassandra_data` and Kassandra settings in `kassandra_data`.
