# Hadoop HDFS for development

This Compose project runs Apache Hadoop 3.5.0 with one NameNode and one
DataNode. Replication is set to 1, so there is no redundant copy of the data.

## Files

| File | Purpose |
| --- | --- |
| `docker-compose.yaml` | Services, HDFS settings, health checks, ports and persistent volumes |
| `.env` | Local bind IP, HTTP ports and NameNode RPC port |
| `.env.example` | Template for a new installation |
| `.gitignore` | Keeps the local `.env` out of Git |
| `README.md` | Setup, access and operating instructions |

The image generates `core-site.xml` and `hdfs-site.xml` from the environment
settings in Compose. No separate XML files or Dockerfile are required.

## Start and connect

Run these commands from the `hadoop` directory. If `.env` is missing, run
`cp .env.example .env` first. Set `HADOOP_BIND_IP` to the Docker host's private
IPv4 address for network access, or keep the example's `127.0.0.1` for local
access. WebHDFS on `http://namenode:9870` redirects clients to `datanode`
on `DATANODE_HTTP_PORT` (default 9864). Docker resolves that name on
`office_network`. External clients following redirects need their DNS or
hosts file to map `datanode` to the Docker host's reachable IP.

**Use a trusted network only.** These HTTP endpoints use Hadoop simple mode
without verified user identities or TLS. WebHDFS allows file operations.
Restrict all published ports to trusted clients.

```sh
docker compose up -d --wait
docker compose ps
docker compose exec namenode hdfs dfsadmin -report
```

Use the addresses shown by `docker compose ps` in a browser.

| Service | URL | Default port |
| --- | --- | --- |
| NameNode dashboard and file browser | `http://<HADOOP_BIND_IP>:<NAMENODE_HTTP_PORT>/dfshealth.html` | 9870 |
| DataNode dashboard | `http://<HADOOP_BIND_IP>:<DATANODE_HTTP_PORT>/datanode.html` | 9864 |

The NameNode RPC endpoint is `hdfs://<HADOOP_BIND_IP>:<NAMENODE_RPC_PORT>`
(default port 8020). Use it with an HDFS client for metadata operations.
External native clients also need a reachable DataNode transfer address
on port 9866 to read or write blocks. This Compose file publishes only
the DataNode HTTP port. For full HDFS access inside the Compose network,
use `hdfs://namenode:8020`.

```sh
docker compose exec namenode hdfs dfs -ls /
docker compose logs -f namenode datanode
```

## Stop and retain data

`docker compose down` keeps the NameNode metadata in `hadoop_namenode_data`
and the DataNode blocks in `hadoop_datanode_data`. Keep both volumes together.
The NameNode formats its storage only when its name directory is absent.
Adding `-v` to the down command deletes both volumes and the HDFS data.
