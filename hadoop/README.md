# Hadoop HDFS for development

This Compose project runs Apache Hadoop 3.5.0 with one NameNode and one
DataNode. Replication is set to 1, so there is no redundant copy of the data.

## Configure the cluster

Start the [shared network](../network/README.md). From `hadoop/` run
`test -f .env || cp .env.example .env`. Keep `HADOOP_BIND_IP=127.0.0.1`
for local use. The image generates its XML configuration from
[docker-compose.yaml](docker-compose.yaml).

| Setting | Default | Purpose |
| --- | --- | --- |
| `NAMENODE_RPC_PORT` | 8020 | Published metadata RPC port |
| `NAMENODE_HTTP_PORT` | 9870 | Published NameNode UI and WebHDFS port |
| `DATANODE_HTTP_PORT` | 9864 | Both the published and advertised DataNode HTTP port |

The additional HTTPS, transfer, IPC and TLS settings in `.env.example` are
unused by this Compose file.

**Use a trusted network only.** These HTTP endpoints use Hadoop simple mode
without verified user identities or TLS. WebHDFS allows file operations.
Restrict all published ports to trusted clients.

```sh
docker compose config --quiet
docker compose up -d --wait
docker compose ps
docker compose exec namenode hdfs dfsadmin -report
```

Look for `Live datanodes (1)` in the report. If the count stays at zero,
inspect `docker compose logs --tail 80 namenode datanode` before writing files.

## Connect to HDFS

Use the addresses shown by `docker compose ps` in a browser.

| Service | URL | Default port |
| --- | --- | --- |
| NameNode dashboard and file browser | `http://<HADOOP_BIND_IP>:<NAMENODE_HTTP_PORT>/dfshealth.html` | 9870 |
| DataNode dashboard | `http://<HADOOP_BIND_IP>:<DATANODE_HTTP_PORT>/datanode.html` | 9864 |

WebHDFS redirects file requests to `datanode` on `DATANODE_HTTP_PORT`.
Docker resolves this name on the bridge. If a remote client can list files
but cannot download one, check that its DNS or hosts file maps `datanode`
to the reachable Docker host and that the HTTP port is accessible.

The NameNode RPC endpoint is `hdfs://<HADOOP_BIND_IP>:<NAMENODE_RPC_PORT>`
(default port 8020). Use it with an HDFS client for metadata operations.
External native clients also need a reachable DataNode transfer address
on port 9866 to read or write blocks. This Compose file publishes only
the DataNode HTTP port. For full HDFS access inside the Compose network,
use `hdfs://namenode:8020`.

```sh
docker compose exec namenode hdfs dfs -ls /
docker compose exec namenode hdfs dfs -df -h /
```

## Stop and retain data

`docker compose down` keeps the NameNode metadata in `hadoop_namenode_data`
and the DataNode blocks in `hadoop_datanode_data`. Keep both volumes together.
The NameNode formats its storage only when its name directory is absent.
Adding `-v` to the down command deletes both volumes and the HDFS data.
