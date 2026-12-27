from collections import Counter
from dataclasses import asdict, dataclass, field
from time import monotonic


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

    def record(self, result, elapsed_ms, slow):
        self.inserted += result.inserted
        self.conflicts += result.conflicts
        self.unconfirmed += result.unconfirmed
        self.batches += 1
        self.slow_batches += int(slow)
        self.write_ms += elapsed_ms
        self.max_batch_ms = max(self.max_batch_ms, elapsed_ms)
        self.errors = dict(Counter(self.errors) + Counter(result.errors))

    def snapshot(self):
        return {
            **asdict(self),
            "attempted": self.attempted,
            "write_ms": round(self.write_ms, 2),
            "max_batch_ms": round(self.max_batch_ms, 2),
        }


class MetricsCollector:
    """Only the coordinator updates counters, after each worker pool result."""

    def __init__(self, clock=monotonic):
        self.clock = clock
        self.started = clock()
        self.tables = {}
        self.plan = {}

    def set_plan(self, plans):
        jobs = [p.job for parent, children in plans for p in [parent, *children]]
        self.plan = {"planned_tables": len(jobs), "max_rows": sum(job.count for job in jobs)}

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
