# Jaeger distributed tracing

This single container runs the Jaeger UI and an OpenTelemetry trace
collector. It keeps up to 10,000 traces in memory. Restarting clears them.
Use a trusted network because the endpoints have no login or TLS.

## Start the collector

Start the [shared network](../network/README.md). In `jaeger/` use the
loopback address in the template for local access. Set `JAEGER_BIND_IP`
to a private host address only for trusted remote clients.

```sh
test -f .env || cp .env.example .env
docker compose config --quiet
docker compose up -d --wait
docker compose ps
```

| Purpose | Default address |
| --- | --- |
| Browser UI | `http://<JAEGER_BIND_IP>:16686` |
| OTLP gRPC | `<JAEGER_BIND_IP>:4317` |
| OTLP HTTP traces | `http://<JAEGER_BIND_IP>:4318/v1/traces` |

## Send traces

Configure an instrumented application's OpenTelemetry SDK to export traces.
For HTTP on `office_network`, set the following in the application environment.
For an application on the Docker host, replace `jaeger` with the published
address and use the corresponding host port.

```dotenv
OTEL_SERVICE_NAME=my-poc
OTEL_EXPORTER_OTLP_TRACES_PROTOCOL=http/protobuf
OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=http://jaeger:4318/v1/traces
```

For a gRPC exporter use `jaeger:4317` with plaintext transport on the
trusted bridge. The [collector pipeline](jaeger.yaml) accepts traces only.

## Verify a trace

1. Generate a request in the instrumented application.
2. Open [Jaeger](http://127.0.0.1:16686/) with the example settings.
3. Choose `my-poc`, adjust the lookback to include your request, then select
   **Find Traces**. Open a trace to inspect its spans and durations.

If the service list is empty, check that the application actually exports
spans and that its protocol matches the port. The container health check
queries the UI's service endpoint and can pass before any traces arrive.
Inspect `docker compose logs --tail 80 jaeger` for collector errors.

Use `docker compose down` to stop Jaeger. Save any traces you need first.
