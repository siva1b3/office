# Elasticsearch and Kibana for development

Run Elasticsearch and Kibana 9.5.7 on **one Docker host**. Other PCs use a
browser to explore logs in Kibana or send JSON to the Elasticsearch API.
Running Compose on another PC creates a separate stack.

[Linux setup](#prepare-a-new-linux-host) · [Start and log in](#start-and-log-in) · [Test a log](#write-and-find-your-first-log) ·
[Connect an application](#connect-an-application) · [Offline Windows setup](#install-on-an-offline-windows-host) ·
[Troubleshooting](#troubleshooting)

## Prepare a new Linux host

Start the [shared network](../network/README.md). From `elasticsearch/`,
use the following block for a **fresh installation with empty volumes**.
It generates two passwords and three independent Kibana encryption keys
and refuses to overwrite `.env`. For an existing deployment, retain the
original credentials and keys. For Windows, see [offline installation](#install-on-an-offline-windows-host).

```sh
(
  set -euC
  umask 077
  {
    printf '%s\n' ELASTIC_BIND_IP=127.0.0.1 ELASTICSEARCH_PORT=9200 KIBANA_PORT=5601
    for name in ELASTIC_PASSWORD KIBANA_PASSWORD SESSION_KEY OBJECT_KEY REPORT_KEY
    do
      value=$(openssl rand -hex 32)
      printf '%s=%s\n' "$name" "$value"
    done
  } > .env
)
```

Keep a private backup of `.env`. For LAN access, set `ELASTIC_BIND_IP`
to the host's stable private IPv4 address before starting. The setup service
uses it for certificate generation. For Docker clients such as
[Filebeat](../filebeat/README.md), use `https://elasticsearch:9200`.

## Start and log in

Examples use the local address `127.0.0.1`. For remote clients, substitute
the configured private IP and published ports in the URLs and commands.

| Open | Development address | Purpose |
| --- | --- | --- |
| [Kibana](https://127.0.0.1:5601/login) | `https://127.0.0.1:5601` | Browser login and dashboards |
| [Dev Tools](https://127.0.0.1:5601/app/dev_tools#/console) | `https://127.0.0.1:5601/app/dev_tools#/console` | Run Elasticsearch requests |
| [Discover](https://127.0.0.1:5601/app/discover) | `https://127.0.0.1:5601/app/discover` | Search and filter logs |
| [Elasticsearch](https://127.0.0.1:9200/) | `https://127.0.0.1:9200` | JSON API for applications |

### 1. Start the stack on the Docker host

Open a terminal in the folder containing `docker-compose.yaml` and `.env`.
On the Ubuntu development host, run `cd ~/office/elasticsearch`.
If the stack is already running, just check its status.

```sh
docker compose config --quiet
docker compose up -d
docker compose ps -a
```

Allow a few minutes on first startup. Repeat `docker compose ps -a` until
you see the following states. Kibana may show `Created` while it waits.

| Service | Ready state | What it does |
| --- | --- | --- |
| `setup` | `Exited (0)` | Prepares certificates and sets the internal Kibana password |
| `elasticsearch` | `Up (healthy)` | Stores and searches logs |
| `kibana` | `Up (healthy)` | Serves the login page and user interface |

### 2. Trust this deployment's certificate

Both ports use **HTTPS**. Export the current public certificate authority
(CA) certificate from the running service. Use a separate filename so the
repository's example cannot be mistaken for this deployment's CA.

```sh
docker compose cp elasticsearch:/usr/share/elasticsearch/config/certs/ca.crt ./office-ca.crt
```

Copy only `office-ca.crt` to each client over a trusted channel. Compare the SHA-256
file hash on both machines using `sha256sum office-ca.crt` on Linux or
`Get-FileHash .\office-ca.crt` in PowerShell. If the hashes match and you trust this
installation, run the following in PowerShell on the Windows client. This
adds the CA to the current user's trusted roots.

```powershell
Import-Certificate -FilePath .\office-ca.crt -CertStoreLocation Cert:\CurrentUser\Root
```

Restart the browser. If your browser manages certificates separately, import
the verified CA into its certificate store. Applications can use `office-ca.crt`
directly. Repeat this step when the deployment generates a new CA.

### 3. Sign in to Kibana

1. On the Docker host, open [Kibana](https://127.0.0.1:5601/login).
2. Choose **Log in with Elasticsearch** if a provider selection appears.
3. Enter **Username** `elastic`. For **Password**, use the value after
   `ELASTIC_PASSWORD=` in the Docker host's private `.env` file.
4. Select **Log in**. If the welcome screen appears, select **Explore on my own**.
   No enrollment token is required.

The administrator can view just the password line in a private terminal
from the Compose directory. These commands print the secret on screen.

| Host | Command |
| --- | --- |
| Ubuntu | `grep '^ELASTIC_PASSWORD=' .env` |
| Windows PowerShell | `Select-String -Path .env -Pattern '^ELASTIC_PASSWORD='` |

Keep `.env` private. The `kibana_system` account and `KIBANA_PASSWORD` are for
Kibana's internal connection. Use individual accounts for other people and
[restricted API keys](#connect-an-application) for applications.

### 4. Check the connection

Open **Dev Tools → Console** using Kibana's search bar. Paste the request
below into the left pane, place the cursor on it and click **▶ Run** or
press **Ctrl + Enter**.

```http
GET _cluster/health
```

A JSON response with `number_of_nodes: 1` confirms Kibana can query this
single-node cluster. Green means all shards are assigned. Yellow can occur
when an index requests a replica on a single node. If the status is red,
check the [logs](#troubleshooting) before ingesting data.

To test the API directly from Windows, run this in the folder containing
`office-ca.crt`. Enter the same administrator password when prompted.

```powershell
curl.exe --cacert office-ca.crt -u elastic "https://127.0.0.1:9200/_cluster/health"
```

## Write and find your first log

In **Dev Tools → Console**, run each request separately.

**Create a test index once.** The index uses zero replicas for this one-node
POC. If `poc-logs` already exists, skip this request.

```http
PUT poc-logs
{
  "settings": { "number_of_replicas": 0 },
  "mappings": { "properties": { "@timestamp": { "type": "date" } } }
}
```

**Write one document.** The timestamp is a fixed example. The response
should contain `"result": "created"`.

```http
POST poc-logs/_doc?refresh=wait_for
{
  "@timestamp": "2026-12-14T00:00:00Z",
  "level": "INFO",
  "service": "demo",
  "message": "First test log"
}
```

**Read it back.** Look for `First test log` under `hits.hits`.

```http
GET poc-logs/_search
{
  "query": { "match": { "message": "First test log" } }
}
```

**Find it in Discover.**

1. Search Kibana for **Data Views** and choose **Create data view**.
2. Set **Name** and **Index pattern** to `poc-logs`.
3. For this example choose **I don't want to use the time filter** so the
   fixed timestamp stays visible. Save the data view to Kibana.
4. Open **Discover**, select `poc-logs` in the data view menu and search
   for `message: "First test log"`. Expand the row to inspect the fields.

For live logs, use `@timestamp` as the time field and choose a time range
that includes the documents. The default **All logs** view may exclude
`poc-logs`.

## Connect an application

After creating `poc-logs`, run the following in Console once per application.
Give each key a distinct name. This role lets the writer add documents to
that index without granting read, update or delete access.

```http
POST _security/api_key
{
  "name": "poc-log-writer",
  "role_descriptors": {
    "writer": {
      "indices": [{ "names": ["poc-logs"], "privileges": ["create_doc"] }]
    }
  }
}
```

Save the returned `encoded` value in the application's secret store. Configure
the client to trust this host's `office-ca.crt` and send the following request to
Elasticsearch on port **9200**. Replace the placeholder and timestamp.

```http
POST https://127.0.0.1:9200/poc-logs/_doc
Authorization: ApiKey <encoded>
Content-Type: application/json

{"@timestamp":"2026-12-14T00:00:00Z","level":"INFO","message":"Hello from my application"}
```

## Install on an offline Windows host

Use an x86-64 Docker host with Linux containers and Docker Compose v2 or
newer. Restrict the ports to trusted clients. Setup and Kibana connect to
`https://elasticsearch:9200` over `office_network`. Create the network first
with the network project or `docker network create office_network` for
a standalone offline installation. Choose a stable host IP for LAN clients.

### Transfer the two images

On a connected Linux-container host, pull any missing images and export both.

```powershell
docker pull elasticsearch:9.5.7
docker pull elastic/kibana:9.5.7
docker image save -o elastic-stack-images.tar elasticsearch:9.5.7 elastic/kibana:9.5.7
```

Transfer the archive, `docker-compose.yaml`, `.gitignore` and this README.
Keep `.env`, any populated `.env.example` and certificates on the source host.
Generate fresh credentials for each installation. In PowerShell, open the copied folder and run the
following once.

```powershell
docker image load -i elastic-stack-images.tar
```

### Create the local configuration

Replace the example LAN address below with the address from `ipconfig`.
Run this block **once on a fresh installation**. It generates separate
random values for both passwords and the three encryption keys.

```powershell
$lan = '192.168.1.20'
if (Test-Path .env) { throw 'Keep the existing .env file' }
$rng = [Security.Cryptography.RandomNumberGenerator]::Create()
$lines = @("ELASTIC_BIND_IP=$lan", "ELASTICSEARCH_PORT=9200", "KIBANA_PORT=5601")
foreach ($name in 'ELASTIC_PASSWORD','KIBANA_PASSWORD','SESSION_KEY','OBJECT_KEY','REPORT_KEY') {
    $bytes = New-Object byte[] 32
    $rng.GetBytes($bytes)
    $lines += "$name=" + [BitConverter]::ToString($bytes).Replace('-', '')
}
$lines | Set-Content -Encoding ascii .env
$rng.Dispose()
docker compose config --quiet
```

Protect and back up `.env`. Continue with [Linux setup](#prepare-a-new-linux-host) · [Start and log in](#start-and-log-in).
Use the new host's LAN address in all examples. Local indexing and search
work offline. Online integrations and external content may be unavailable.

## Stop and restart

Run these commands from the Compose directory.

| Task | Command |
| --- | --- |
| Check status, including setup | `docker compose ps -a` |
| Stop and remove containers while keeping volumes | `docker compose down` |
| Start again with existing data | `docker compose up -d` |

**Destructive reset:** `docker compose down -v` deletes all three volumes
below. Use it only when intentionally discarding the entire POC. After a
reset, export and trust the new CA before signing in again.

| Docker volume | Contents |
| --- | --- |
| `elasticsearch_data` | Indices, security accounts and Kibana saved objects |
| `kibana_data` | Kibana instance data |
| `elasticsearch_stack_tls` | Server certificate, private key and public CA certificate |

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Browser cannot connect | Use **HTTPS** and port **5601**. Wait for both services to be healthy. Confirm LAN or VPN access to the host. |
| Certificate name mismatch | Use the configured bind IP. Older certificates may omit the `kibana` DNS name. The generated certificate excludes the EC2 public IP. Importing the CA alone cannot fix a name mismatch. |
| Certificate authority unknown | Export the current `office-ca.crt` again, verify the hash and update client trust. Remove obsolete POC trust entries after a reset. |
| Login rejected | Check the `elastic` username and original password. Changing `ELASTIC_PASSWORD` in `.env` alone does not reset an existing account. |
| Setup exited with a nonzero code | Check the setup logs, credentials and connectivity to `https://elasticsearch:9200` on `office_network`. |
| Discover is empty | Select the correct data view, clear filters, check the time range and run `GET poc-logs/_search` in Console. |
| Host IP changed | Run `docker compose down`, update `ELASTIC_BIND_IP`, start again and distribute the new CA. |

To inspect startup logs without restarting anything, run the following.

```sh
docker compose logs --tail 60 setup elasticsearch kibana
```
