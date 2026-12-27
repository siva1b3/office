from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from time import monotonic

from .log_sanitizer import LogSanitizer
from .run_summary import RunSummary


@dataclass
class TableMetrics:
    requested: int
    inserted: int = 0
    conflicts: int = 0
    unconfirmed: int = 0
    batches: int = 0
    slow_batches: int = 0
    write_ms: float = 0
    max_batch_ms: float = 0
    errors: dict = field(default_factory=dict)
    status: str = "running"

    @property
    def attempted(self):
        return self.inserted + self.conflicts + self.unconfirmed

    def record(self, counts, errors, elapsed_ms, slow):
        self.inserted += counts["inserted"]
        self.conflicts += counts["conflicts"]
        self.unconfirmed += counts["unconfirmed"]
        self.batches += 1
        self.slow_batches += int(slow)
        self.write_ms += elapsed_ms
        self.max_batch_ms = max(self.max_batch_ms, elapsed_ms)
        self.errors = dict(Counter(self.errors) + Counter(errors))

    def snapshot(self):
        return {
            **asdict(self),
            "attempted": self.attempted,
            "write_ms": round(self.write_ms, 2),
            "max_batch_ms": round(self.max_batch_ms, 2),
        }


class MetricsCollector:
    """Only the coordinator updates counters, after each worker pool result."""

    def __init__(self, options=None, clock=monotonic):
        options = options or {}
        self.every = options.get("progress_every", 1)
        self.slow_ms = options.get("slow_batch_ms", 2000)
        self.clock = clock
        self.started = clock()
        self.tables = {}
        self.plan = {}

    def set_plan(self, counts):
        counts = list(counts)
        self.plan = {"planned_tables": len(counts), "max_rows": sum(counts)}

    @contextmanager
    def table(self, target, requested, log):
        stats = self.begin(target, requested)
        start = self.clock()
        log.info("table_started", requested=requested)
        try:
            yield stats
        except (Exception, KeyboardInterrupt) as exc:
            stats.status = "interrupted" if isinstance(exc, KeyboardInterrupt) else "failed"
            log.error(
                "table_failed",
                **stats.snapshot(),
                next_batch=stats.batches + 1,
                **LogSanitizer.failure(exc),
            )
            raise
        stats.status = "partial" if stats.conflicts or stats.unconfirmed else "success"
        duration = self.clock() - start
        emit = log.warning if stats.status == "partial" else log.info
        emit(
            "table_finished",
            **stats.snapshot(),
            elapsed_s=round(duration, 4),
            inserted_per_s=round(stats.inserted / duration, 2) if duration else 0,
        )

    def batch(self, stats, log, counts, errors, elapsed_ms):
        slow = elapsed_ms >= self.slow_ms
        stats.record(counts, errors, elapsed_ms, slow)
        if slow or counts["conflicts"] or counts["unconfirmed"]:
            emit = log.warning
        elif (
            stats.batches == 1
            or stats.batches % self.every == 0
            or stats.attempted == stats.requested
        ):
            emit = log.info
        else:
            emit = log.debug
        emit(
            "batch_finished",
            batch=stats.batches,
            rows=sum(counts.values()),
            elapsed_ms=round(elapsed_ms, 2),
            slow=slow,
            processed=stats.attempted,
            requested=stats.requested,
            progress_pct=round(100 * stats.attempted / stats.requested, 2),
            errors=errors,
            **counts,
        )

    def finish(self, logs, directory, mode, error=None, stage=None):
        details = {}
        if error is not None:
            status, code = (
                ("interrupted", 130) if isinstance(error, KeyboardInterrupt) else ("failed", 1)
            )
            details = {
                "stage": stage,
                **logs.failure(error, include_reason=stage in ("configuration", "preflight")),
            }
        else:
            partial = self.totals["conflicts"] or self.totals["unconfirmed"]
            status, code = ("partial", 2) if partial else ("success", 0)
        summary = RunSummary(logs.context, self, directory)
        return summary.publish(logs.get_logger("run"), status, mode, code, details)

    def begin(self, target, requested):
        if target in self.tables:
            raise ValueError(f"Duplicate metrics target {target}")
        self.tables[target] = TableMetrics(requested)
        return self.tables[target]

    @property
    def totals(self):
        return {
            k: sum(getattr(t, k) for t in self.tables.values())
            for k in ("inserted", "conflicts", "unconfirmed")
        }

    def snapshot(self):
        elapsed = self.clock() - self.started
        totals = self.totals
        return {
            **self.plan,
            **totals,
            "attempted": sum(totals.values()),
            "elapsed_s": round(elapsed, 4),
            "inserted_per_s": round(totals["inserted"] / elapsed, 2) if elapsed else 0,
            "batches": sum(t.batches for t in self.tables.values()),
            "slow_batches": sum(t.slow_batches for t in self.tables.values()),
            "tables": {k: v.snapshot() for k, v in self.tables.items()},
        }
