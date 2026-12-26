"""Preflight every target, then use the same writer and generator for all tables."""

from dataclasses import dataclass, replace
from time import monotonic
from uuid import uuid4

from cassandra_client import get_logger, load_config
from cassandra_client.data_inserter import CassandraDataInserter
from cassandra_client.health_monitor import is_healthy
from cassandra_client.schema_inspector import get_schema

from .config_loader import TableConfigLoader, TableJob
from .config_validator import TableConfigValidator
from .data_generator import DataGenerator
from .relationship_manager import RelationshipManager


@dataclass
class TablePlan:
    job: TableJob
    schema: object
    columns: dict
    keys: tuple


def empty_counts():
    return {"inserted": 0, "conflicts": 0, "unconfirmed": 0}


class GenerationManager:
    def __init__(self, session, config, logger, base_dir=None):
        self.session = session
        self.config = config
        self.log = logger.bind(run_id=str(uuid4()))
        self.base_dir = base_dir
        self.validator = TableConfigValidator()
        self.relationships = RelationshipManager(self.log)

    def _inspect(self, job, parent_schema=None):
        schema = get_schema(self.session, job.keyspace, job.name)
        columns, keys = self.validator.validate(schema, job, parent_schema)
        self.log.info("table_validated", target=job.qualified_name,
                      max_rows=job.count, columns=len(schema))
        return TablePlan(job, schema, columns, keys)

    def preflight(self):
        loader = TableConfigLoader(self.config, self.base_dir)
        plans = []
        for job in loader.load_jobs():
            parent = self._inspect(job)
            children = [self._inspect(child, parent.schema)
                        for child in self.relationships.get_child_tables(job)]
            plans.append((parent, children))
        return loader, plans

    def _write_table(self, cfg, plan, totals, groups=None):
        job = plan.job
        log = self.log.bind(keyspace=job.keyspace, table=job.name)
        confirmed = []
        counts = empty_counts()
        if not job.count:
            log.info("table_finished", requested=0, **counts)
            return confirmed
        generator = DataGenerator(plan.columns, plan.keys)
        with CassandraDataInserter(
            self.session, job.keyspace, job.name, plan.schema["column_name"],
            cfg.write_timeout, cfg.concurrency, log
        ) as writer:
            for index, batch in enumerate(generator.generate_batches(cfg.batch_size, groups), 1):
                if not is_healthy(self.session):
                    raise RuntimeError(f"{job.qualified_name}: health check failed before batch {index}")
                before = monotonic()
                result = writer.insert_batch(batch)
                for field, value in result.counts.items():
                    counts[field] += value
                    totals[field] += value
                if job.children:
                    confirmed.extend(self.relationships.extract_parent_key(batch[i], plan.keys)
                                     for i in result.inserted_indices)
                emit = log.warning if result.conflicts or result.unconfirmed else log.info
                emit("batch_finished", batch=index, rows=len(batch),
                     elapsed_ms=round((monotonic() - before) * 1000, 1), **result.counts)
        log.info("table_finished", requested=job.count, **counts)
        if job.children and len(confirmed) < job.count:
            log.warning("parents_skipped_for_children", skipped=job.count - len(confirmed))
        return confirmed

    def _write_family(self, cfg, parent, children, totals):
        confirmed = self._write_table(cfg, parent, totals)
        for child in children:
            link = self.relationships.prepare_child_generation_plan(confirmed, child.job)
            job = replace(child.job, count=link.count)
            # Allocate quotas once across the actual child total, independent of batch size.
            if job.count and job.count != child.job.count:
                columns, keys = self.validator.validate(child.schema, job, parent.schema)
                child = TablePlan(job, child.schema, columns, keys)
            else:
                child = replace(child, job=job)
            self._write_table(cfg, child, totals, link.groups)

    def run(self):
        started = monotonic()
        totals = empty_counts()
        try:
            cfg, plans = self.preflight()
            targets = [item.job for parent, children in plans for item in [parent, *children]]
            self.log.info("run_started", targets=[job.qualified_name for job in targets],
                          max_rows=sum(job.count for job in targets))
            for parent, children in plans:
                self._write_family(cfg, parent, children, totals)
        except Exception:
            self.log.exception("run_failed", elapsed_s=round(monotonic() - started, 3), **totals)
            raise
        partial = bool(totals["conflicts"] or totals["unconfirmed"])
        emit = self.log.warning if partial else self.log.info
        emit("run_finished", partial=partial, elapsed_s=round(monotonic() - started, 3), **totals)
        return totals


def run_generation(session):
    return GenerationManager(session, load_config(), get_logger("generation")).run()
