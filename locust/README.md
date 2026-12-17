# Step 9 — Locust

Run commands from this directory with the [shared network](../network/) running.

```sh
docker compose up -d --wait
```

Open [Locust](http://127.0.0.1:8089/). For a remote Docker host, run
`ssh -N -L 8089:127.0.0.1:8089 ubuntu@YOUR_SERVER` on your computer first.
Keep the dashboard on localhost. Anyone with access can launch tests.

## Select an API

The dashboard starts idle. The default target is `GET http://python:8000/`
on the [Python workspace](../python/). Start Django on `0.0.0.0:8000` and
include `python` in Django's `ALLOWED_HOSTS` before testing that service.
The health check only verifies the dashboard.

To change targets, copy `.env.example` to `.env` if missing. Set
`LOCUST_HOST` to the service URL reachable from Docker and `TARGET_PATH`
to a read-only route such as `/api/status/`. Run `docker compose up -d`
to apply changes. Use only services you have permission to load test.

Start with 3 users, 1 new user per second and a 30-second duration in the
dashboard. Each user waits 1–3 seconds between requests. Check Statistics,
Charts and Failures, then download results from the dashboard.

## Save a headless report

With the target running, use a separate container for a timed test.

```sh
run="reports/$(date -u +%Y%m%dT%H%M%SZ)"
docker compose run --rm locust --headless -u 3 -r 1 -t 30s \
  --html "$run.html" --csv "$run"
```

Open the HTML report or inspect the CSV files in `reports/` for request
counts, failures, throughput and response time percentiles. Git ignores
generated reports. Stop the dashboard with `docker compose down`.
