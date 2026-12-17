# Locust API load tests

Use Locust to simulate concurrent HTTP clients and measure request rates,
failures and response times. The checked-in [Compose file](docker-compose.yaml)
sets the image, network and dashboard port. **A fresh checkout needs a test
file and a mount for it.** The example below also mounts a report directory.

## Prepare a local test

Start the [shared network](../network/README.md). From `locust/` run
`test -f .env || cp .env.example .env` and `mkdir -p reports`.

| Setting | Example | Purpose |
| --- | --- | --- |
| `LOCUST_HOST` | `http://python:8000` | Base URL reachable from Docker |
| `TARGET_PATH` | `/` | Read-only route used by the example |
| `LOCUST_BIND_IP` | `127.0.0.1` | Keep the unauthenticated dashboard local |
| `LOCUST_WEB_PORT` | `8089` | Published dashboard port |

For the [Django workspace](../python/README.md), start the development server
on `0.0.0.0:8000` and allow `python` in `ALLOWED_HOSTS`. Choose a working
route on a service you have permission to test.

If you have no scenario yet, save this as `locustfile.py` in this directory.

```python
import os
from locust import HttpUser, between, task


class ApiUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def get_endpoint(self):
        self.client.get(os.environ.get("TARGET_PATH", "/"))
```

Add the following to `docker-compose.override.yaml` beside the base file.
Merge the volumes if you already have an override. Compose loads this file
automatically when run from this directory without `-f`.

```yaml
services:
  locust:
    volumes:
      - ./locustfile.py:/mnt/locust/locustfile.py:ro
      - ./reports:/mnt/locust/reports
```

## Start the dashboard

```sh
docker compose config --quiet
docker compose up -d --wait
docker compose ps
```

Open [Locust](http://127.0.0.1:8089/) locally or use
[SSH forwarding](../network/README.md#open-a-remote-dashboard) on port 8089.
The dashboard starts idle. Confirm the host, then try 3 users, 1 new user
per second and a 30-second duration. Each user waits 1–3 seconds between
requests. Review **Statistics**, **Charts** and **Failures**.

## Save a timed report

Run a separate test container with the same scenario and target.

```sh
run="reports/$(date -u +%Y%m%dT%H%M%SZ)"
docker compose run --rm locust --headless -u 3 -r 1 -t 30s \
  --html "$run.html" --csv "$run"
```

Open the timestamped HTML report or inspect `*_stats.csv` for the failure
count and response time percentiles. Git ignores the generated reports.

## Troubleshoot and stop

- **Missing locustfile** — Check the override filename and confirm that
  `locustfile.py` is a file before starting the container.
- **Connection refused** — Check the application process and container port.
  Inside Locust, `localhost` points back to Locust.
- **HTTP 400 or 404** — Check Django's allowed hostnames and the requested path.
- **Report permission denied** — Check that the container user can write to `reports/`.

Run `docker compose down` to stop the dashboard. Saved reports remain on the host.
