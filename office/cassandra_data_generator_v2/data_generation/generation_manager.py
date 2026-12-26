"""Coordinate preflight, generation, and insertion. Never create a new session."""

from time import monotonic
from uuid import uuid4

from cassandra_client import get_logger, load_config
from cassandra_client.data_inserter import CassandraDataInserter
from cassandra_client.health_monitor import is_healthy
from cassandra_client.schema_inspector import get_schema

from .config_loader import TableConfigLoader
from .config_validator import TableConfigValidator
from .data_generator import DataGenerator


class GenerationManager:
    def __init__(self, session, config, logger, base_dir=None):
        self.session = session
        self.config = config
        self.log = logger.bind(run_id=str(uuid4()))
        self.base_dir = base_dir
        self.validator = TableConfigValidator()

    def preflight(self):
        loader = TableConfigLoader(self.config, self.base_dir)
        plans = []
        for job in loader.load_jobs():
            schema = get_schema(self.session, job.keyspace, job.name)
            columns, keys = self.validator.validate(schema, job)
            plans.append((job, columns, keys))
            self.log.info("table_validated", keyspace=job.keyspace, table=job.name,
                          count=job.count, columns=len(columns))
        return loader, plans

    def run(self):
        started = monotonic()
        totals = {"inserted": 0, "conflicts": 0, "unconfirmed": 0}
        try:
            cfg, plans = self.preflight()
            requested = sum(job.count for job, _, _ in plans)
            self.log.info("run_started", targets=[job.qualified_name for job, _, _ in plans],
                          requested=requested)
            for job, columns, keys in plans:
                log = self.log.bind(keyspace=job.keyspace, table=job.name)
                generator = DataGenerator(columns, keys)
                with CassandraDataInserter(
                    self.session, job.keyspace, job.name, columns,
                    cfg.write_timeout, cfg.concurrency, log
                ) as writer:
                    for index, batch in enumerate(generator.generate_batches(cfg.batch_size), 1):
                        if not is_healthy(self.session):
                            raise RuntimeError(f"{job.qualified_name}: health check failed before batch {index}")
                        before = monotonic()
                        result = writer.insert_batch(batch)
                        for field in totals:
                            totals[field] += getattr(result, field)
                        log.info("batch_finished", batch=index, rows=len(batch),
                                 elapsed_ms=round((monotonic() - before) * 1000, 1),
                                 **vars(result))
                        if result.conflicts or result.unconfirmed:
                            raise RuntimeError(f"{job.qualified_name}: incomplete batch {index}. See batch counts.")
                log.info("table_finished", inserted=job.count)
                del generator
        except Exception:
            self.log.exception("run_failed", elapsed_s=round(monotonic() - started, 3), **totals)
            raise
        self.log.info("run_finished", elapsed_s=round(monotonic() - started, 3), **totals)
        return totals


def run_generation(session):
    return GenerationManager(session, load_config(), get_logger("generation")).run()
