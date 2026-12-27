from time import monotonic

from cassandra_client.data_inserter import CassandraDataInserter
from core.exceptions import HealthCheckError
from observability.log_events import Event
from observability.log_sanitizer import LogSanitizer

from .data_generator import DataGenerator
from .relationship_manager import RelationshipManager


class TableExecutor:
    """Generate one table and return keys of successfully inserted parents."""

    def __init__(
        self, client, settings, metrics, log, logging_options, writer_factory=CassandraDataInserter
    ):
        self.client = client
        self.settings = settings
        self.metrics = metrics
        self.log = log
        self.progress_every = logging_options.get("progress_every", 1)
        self.slow_ms = logging_options.get("slow_batch_ms", 2000)
        self.writer_factory = writer_factory

    def execute(self, plan, groups=None):
        job = plan.job
        log = self.log.bind(keyspace=job.keyspace, table=job.name)
        stats = self.metrics.begin(job.qualified_name, job.count)
        started = monotonic()
        log.info(Event.TABLE_START, requested=job.count)
        try:
            confirmed = self._write(plan, groups, stats, log) if job.count else []
        except (Exception, KeyboardInterrupt) as exc:
            stats.status = "interrupted" if isinstance(exc, KeyboardInterrupt) else "failed"
            log.error(
                Event.TABLE_FAILED,
                **stats.snapshot(),
                next_batch=stats.batches + 1,
                **LogSanitizer.failure(exc),
            )
            raise
        stats.status = "partial" if stats.conflicts or stats.unconfirmed else "success"
        elapsed = monotonic() - started
        emit = log.warning if stats.status == "partial" else log.info
        emit(
            Event.TABLE_FINISH,
            **stats.snapshot(),
            elapsed_s=round(elapsed, 4),
            inserted_per_s=round(stats.inserted / elapsed, 2) if elapsed else 0,
        )
        if job.children and len(confirmed) < job.count:
            log.warning(Event.SKIP, skipped=job.count - len(confirmed))
        return confirmed

    def _write(self, plan, groups, stats, log):
        cfg = self.settings
        job = plan.job
        confirmed = []
        generator = DataGenerator(plan.columns, plan.keys)
        with self.writer_factory(
            self.client.session,
            job.keyspace,
            job.name,
            plan.schema["column_name"],
            cfg.write_timeout,
            cfg.concurrency,
            log,
        ) as writer:
            for index, batch in enumerate(generator.generate_batches(cfg.batch_size, groups), 1):
                if not self.client.is_healthy():
                    raise HealthCheckError(
                        f"{job.qualified_name}: health check failed before batch {index}"
                    )
                before = monotonic()
                result = writer.insert_batch(batch, index)
                duration = (monotonic() - before) * 1000
                slow = duration >= self.slow_ms
                stats.record(result, duration, slow)
                if job.children:
                    confirmed.extend(
                        RelationshipManager.extract_parent_key(batch[i], plan.keys)
                        for i in result.inserted_indices
                    )
                if slow or result.conflicts or result.unconfirmed:
                    emit = log.warning
                elif index == 1 or index % self.progress_every == 0 or stats.attempted == job.count:
                    emit = log.info
                else:
                    emit = log.debug
                emit(
                    Event.BATCH,
                    batch=index,
                    rows=len(batch),
                    elapsed_ms=round(duration, 2),
                    slow=slow,
                    processed=stats.attempted,
                    requested=job.count,
                    progress_pct=round(100 * stats.attempted / job.count, 2),
                    errors=result.errors,
                    **result.counts,
                )
        return confirmed
