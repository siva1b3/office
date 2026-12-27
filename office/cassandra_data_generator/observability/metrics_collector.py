from contextlib import contextmanager
from dataclasses import dataclass
from time import monotonic

from .run_summary import RunSummary


@dataclass
class TableMetrics:
    requested: int
    total_batches: int
    inserted: int = 0
    conflicts: int = 0
    unconfirmed: int = 0
    batches: int = 0
    status: str = "running"
    elapsed_s: float = 0

    @property
    def attempted(self):
        return self.inserted + self.conflicts + self.unconfirmed

    def record(self, counts):
        self.batches += 1
        self.inserted += counts["inserted"]
        self.conflicts += counts["conflicts"]
        self.unconfirmed += counts["unconfirmed"]


class MetricsCollector:
    """Count confirmed outcomes on the coordinator thread and print each batch once."""

    def __init__(self, options=None, clock=monotonic):
        self.slow_ms = (options or {}).get("slow_batch_ms", 2000)
        self.clock = clock
        self.started = clock()
        self.tables = {}
        self.plan = {}

    def set_plan(self, counts):
        counts = list(counts)
        self.plan = {"planned_tables": len(counts), "max_rows": sum(counts)}

    @contextmanager
    def table(self, target, requested, log, batch_size):
        if target in self.tables:
            raise ValueError(f"Duplicate metrics target {target}")
        stats = TableMetrics(requested, (requested + batch_size - 1) // batch_size)
        self.tables[target] = stats
        start = self.clock()
        try:
            yield stats
        except (Exception, KeyboardInterrupt) as exc:
            stats.status = "interrupted" if isinstance(exc, KeyboardInterrupt) else "failed"
            log.error("table_failed", next_batch=stats.batches + 1, error_type=type(exc).__name__)
            raise
        else:
            stats.status = "partial" if stats.conflicts or stats.unconfirmed else "success"
            if not requested:
                log.info("table_finished", requested=0)
        finally:
            stats.elapsed_s = self.clock() - start

    def batch(self, stats, log, counts, errors, elapsed_ms):
        stats.record(counts)
        slow = elapsed_ms >= self.slow_ms
        if counts["unconfirmed"]:
            emit = log.error
        elif slow or counts["conflicts"]:
            emit = log.warning
        else:
            emit = log.info
        emit(
            "batch_finished",
            batch=stats.batches,
            total_batches=stats.total_batches,
            elapsed_ms=elapsed_ms,
            slow=slow,
            processed=stats.attempted,
            requested=stats.requested,
            progress_pct=100 * stats.attempted / stats.requested,
            errors=errors,
            **counts,
        )

    def finish(self, logs, mode, error=None, stage=None):
        if isinstance(error, KeyboardInterrupt):
            status, code = "interrupted", 130
            logs.get_logger("run").warning("run_interrupted", stage=stage)
        elif error is not None:
            status, code = "failed", 1
            logs.get_logger("run").error(
                "run_failed",
                stage=stage,
                **logs.failure(error, include_reason=stage in ("configuration", "preflight")),
            )
        elif self.totals["conflicts"] or self.totals["unconfirmed"]:
            status, code = "partial", 2
        else:
            status, code = "success", 0
        RunSummary(logs.console).show(mode, status, self)
        return code

    @property
    def totals(self):
        return {
            key: sum(getattr(t, key) for t in self.tables.values())
            for key in ("inserted", "conflicts", "unconfirmed")
        }
