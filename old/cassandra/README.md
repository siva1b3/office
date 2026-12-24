# Cassandra with Cassandra Web and Kassandra

One Apache Cassandra node serves both web clients. This setup has no login
or TLS. Anyone who can reach the ports may read or change data. Limit access
to trusted client IPs and use disposable data only.

## Start the node and clients

Start the [shared network](../network/README.md). In `cassandra/` run
`test -f .env || cp .env.example .env`. The template leaves
`CASSANDRA_BIND_IP` blank. Set it to `127.0.0.1` for local access or a
private host IP for trusted clients. All three published ports use this address.

The node has a 1 GiB Java heap. Both web clients wait for a successful CQL
query before starting, so allow several minutes on first boot.

```sh
docker compose config --quiet
docker compose up -d --wait --wait-timeout 240
docker compose ps
```

## Connect to the node

| Service | Default address | How to connect |
| --- | --- | --- |
| Cassandra | `<CASSANDRA_BIND_IP>:9042` | CQL client such as cqlsh |
| Cassandra Web | `http://<CASSANDRA_BIND_IP>:8083` | Open in a browser |
| Kassandra | `http://<CASSANDRA_BIND_IP>:8501` | Open in a browser and create a connection |

Cassandra Web connects automatically. In Kassandra, add a profile called
`POC` with host `cassandra`, port `9042` and local datacenter `datacenter1`.
Leave the username and password blank and SSL off. Save and connect.

Both clients use `cassandra:9042` regardless of the published `CASSANDRA_PORT`.
Update existing Kassandra profiles manually.

## Verify the connection

```sh
docker compose exec cassandra cqlsh -e "SELECT cluster_name, data_center, release_version FROM system.local;"
```

Expect a row with the cluster name `Cassandra POC`, the data center and
the running Cassandra version. Use the returned data center in Kassandra
if it differs from the example. If a web client stays in the created state,
check `docker compose logs --tail 80 cassandra` and the node's health first.

## Stop and retain data

Stopping with `docker compose down` preserves Cassandra data in
`cassandra_data` and Kassandra settings in `kassandra_data`.
