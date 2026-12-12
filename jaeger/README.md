# Jaeger POC

This single container runs the Jaeger UI and an OpenTelemetry trace
collector. It keeps up to 10,000 traces in memory. Restarting clears them.
Use a trusted network because the endpoints have no login or TLS.

## Start

From this folder, copy `.env.example` to `.env` if missing. Use the Docker
host's private IPv4 address for `JAEGER_BIND_IP` to allow network clients.

```sh
docker compose up -d --wait
docker compose ps
```

| Purpose | Default address |
| --- | --- |
| Browser UI | `http://<JAEGER_BIND_IP>:16686` |
| OTLP gRPC | `<JAEGER_BIND_IP>:4317` |
| OTLP HTTP traces | `http://<JAEGER_BIND_IP>:4318/v1/traces` |

## Send traces

For an application with an OpenTelemetry SDK, set these environment variables
using the host IP reachable from the application.

```dotenv
OTEL_SERVICE_NAME=my-poc
OTEL_EXPORTER_OTLP_TRACES_PROTOCOL=http/protobuf
OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=http://<JAEGER_BIND_IP>:4318/v1/traces
```

Generate a request in the application, select its service in Jaeger and
choose Find Traces. Run `docker compose down` to stop Jaeger.
