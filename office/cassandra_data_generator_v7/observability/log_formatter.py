import logging

import structlog
from rich.text import Text


class TerminalHandler(logging.Handler):
    """Print one physical log record without Rich padding or line wrapping."""

    COLORS = {"INFO": "cyan", "WARN": "bold yellow", "ERROR": "bold red", "DEBUG": "dim"}

    def __init__(self, console, context):
        super().__init__()
        self.console = console
        self.context = context

    def emit(self, record):
        level = "WARN" if record.levelno == logging.WARNING else record.levelname
        line = Text(self.context.now() + "  ", style="default")
        line.append(f"{level:<5} ", style=self.COLORS.get(level, "bold red"))
        line.append(record.getMessage(), style="not dim")
        self.console.print(line, soft_wrap=True, highlight=False)


class LogFormatter:
    """Translate structured events to short messages before terminal rendering."""

    def __init__(self, console, debug=False):
        self.console = console
        self.debug = debug

    def __call__(self, logger, method, event):
        name = event["event"]
        if name == "batch_finished":
            return self._batch(event)
        message = self._message(name, event)
        if message:
            return message
        if not self.debug:
            raise structlog.DropEvent
        target = event.get("target") or event.get("table", "")
        return f"{name.replace('_', ' ').capitalize()} {target}".strip()

    def _batch(self, e):
        n, total = e["batch"], e["total_batches"]
        digits = max(2, len(str(total)))
        label = f"Batch {n:0{digits}d}/{total:0{digits}d}"
        size = len(str(e["requested"]))
        progress = f"{e['processed']:>{size}}/{e['requested']}"
        pct = f"{e['progress_pct']:6.2f}%"
        duration = f"{e['elapsed_ms']:4.0f} ms"
        details = []
        if e["conflicts"]:
            details.append(f"{e['conflicts']} conflict" + ("s" if e["conflicts"] != 1 else ""))
        if e["unconfirmed"]:
            details.append(f"{e['unconfirmed']} unconfirmed")
            details.extend(f"{kind} x{count}" for kind, count in e["errors"].items())
        if e["slow"]:
            details.append("slow")
        table = (
            f"{e['keyspace']}.{e['table']}" if e.get("show_keyspace") else e.get("table", "rows")
        )
        full = (
            f"{table:<18} | {label} | {e['inserted']:>3} inserted | {progress} | {pct} | {duration}"
        )
        if details:
            full += " | " + ", ".join(details)
        if self.console.is_terminal and len(full) + 16 > self.console.width:
            compact = (
                f"{table} {label} +{e['inserted']} {progress} {pct.strip()} {e['elapsed_ms']:.0f}ms"
            )
            if details:
                compact = (
                    f"{table} {label} +{e['inserted']} "
                    + ", ".join(details)
                    + f" {e['elapsed_ms']:.0f}ms"
                )
            return compact
        return full

    @staticmethod
    def _message(name, e):
        target = e.get("target") or e.get("table", "")
        cause = e.get("reason") or e.get("error_type") or e.get("error")
        if name == "cassandra_connecting":
            return f"Connecting to Cassandra (attempt {e['attempt']})"
        if name == "cassandra_connected":
            return "Connected to Cassandra"
        if name == "cassandra_connection_failed":
            return f"Connection failed on attempt {e['attempt']}/{e['max_attempts']} — {cause}"
        if name == "cassandra_health":
            if not e["healthy"]:
                return f"Cassandra health check failed — {cause}"
            if e.get("recovered"):
                return "Cassandra connection recovered"
        if name == "driver_message" and cause:
            return f"Cassandra driver — {cause}"
        if name == "schema_inspection_failed":
            return f"Cannot read schema for {e['keyspace']}.{target} — {cause}"
        if name == "columns_omitted":
            return f"{target} | Unconfigured columns: {', '.join(e['columns'])}"
        if name == "validation_failed":
            return f"Invalid rules for {target} — {cause}"
        if name == "preflight_finished":
            return f"Validated {e['planned_tables']} tables"
        if name == "table_failed":
            return f"{target} stopped at batch {e['next_batch']} — {cause}"
        if name == "parents_skipped_for_children":
            return f"{target} skipped {e['skipped']} unconfirmed or conflicting parents"
        if name == "run_failed":
            return f"Failed during {e['stage']} — {cause}"
        if name == "run_interrupted":
            return f"Interrupted during {e['stage']}"
        if name == "table_finished" and not e["requested"]:
            return f"{target} — no rows requested"
        if name not in {
            "table_started",
            "table_finished",
            "table_validated",
            "schema_inspected",
            "children_planned",
            "health_monitor_started",
            "health_monitor_stopped",
            "cassandra_disconnected",
            "cassandra_health",
            "driver_message",
            "run_started",
        }:
            return str(name).replace("_", " ")
        return None
