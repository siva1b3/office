"""Wire the eight public packages and control execution order.

For normal tuning, edit config.yaml. For workflow changes, start with main().
TablePlanner handles preflight. TableWriter handles one table or batch at a time.
"""

import argparse
import os
from dataclasses import dataclass
from pathlib import Path
from time import monotonic
from typing import Any

from cassandra_client import CassandraClient, HealthMonitor
from configuration import ConfigManager
from data_generation import DataGenerator
from data_insertion import DataInserter
from observability import LoggingManager, MetricsCollector
from relationship_management import RelationshipManager
from schema_inspection import SchemaInspector
from validation import ConfigValidator, SchemaValidator


def main(argv=None) -> int:
    args = parse_args(argv)
    mode = "preflight" if args.preflight else "write"

    try:
        config = ConfigManager(args.config)
        settings = config.data
        ConfigValidator().validate(settings)
        logging = LoggingManager(settings["logging"])
    except (ValueError, OSError, OverflowError) as exc:
        return startup_error(exc)

    with logging as logs:
        log = logs.get_logger("run")
        metrics = MetricsCollector(settings["logging"])
        log.info("run_started", mode=mode)

        stage = "configuration"
        try:
            jobs = config.load_jobs()
            stage = "connect"
            client = CassandraClient(settings["cassandra"], logs.get_logger("connection"))
            with (
                client as session,
                HealthMonitor(session, settings["health"], logs.get_logger("health")) as health,
            ):
                stage = "preflight"
                inspector = SchemaInspector(
                    session, settings["schema"]["timeout"], logs.get_logger("schema")
                )
                planner = TablePlanner(inspector, SchemaValidator(), log)
                tables = planner.prepare_all(jobs)
                metrics.set_plan(table.job.count for table in tables.values())
                log.info("preflight_finished", **metrics.plan)

                if not args.preflight:
                    stage = "write"
                    writer = TableWriter(
                        session=session,
                        health=health,
                        settings=settings["data_insertion"],
                        metrics=metrics,
                        relationships=RelationshipManager(),
                        log=log.bind(
                            show_keyspace=len({t.job.keyspace for t in tables.values()}) > 1
                        ),
                    )
                    write_tables(jobs, tables, writer)

                stage = "shutdown"
        except (Exception, KeyboardInterrupt) as exc:
            return metrics.finish(logs, mode, exc, stage)

        return metrics.finish(logs, mode)


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate synthetic Cassandra data")
    parser.add_argument(
        "--config",
        type=Path,
        default=os.getenv("CASSANDRA_CONFIG") or Path(__file__).with_name("config.yaml"),
        help="Main YAML file (overrides CASSANDRA_CONFIG)",
    )
    parser.add_argument(
        "--preflight", action="store_true", help="Validate every table without writing rows"
    )
    return parser.parse_args(argv)


def startup_error(exc: Exception) -> int:
    """Configuration errors can occur before the configured logger is available."""
    with LoggingManager({}) as fallback:
        fallback.get_logger("startup").error(
            "run_failed",
            stage="configuration",
            exit_code=1,
            **fallback.failure(exc, include_reason=True),
        )
    return 1


@dataclass(frozen=True)
class PreparedTable:
    job: Any  # Returned by ConfigManager.load_jobs(). No private package import.
    schema: dict  # All live columns, including those needed for child validation.
    insert_columns: tuple[str, ...]
    generator: DataGenerator


@dataclass
class TablePlanner:
    inspector: SchemaInspector
    validator: SchemaValidator
    log: Any

    def prepare_all(self, jobs) -> dict[str, PreparedTable]:
        """Validate every family before opening a writer. Names include the keyspace."""
        tables = {}
        for root in jobs:
            parent = self.prepare_table(root)
            tables[root.qualified_name] = parent
            for child in root.children:
                tables[child.qualified_name] = self.prepare_table(child, parent.schema)
        return tables

    def prepare_table(self, job, parent_schema=None) -> PreparedTable:
        schema = self.inspector.inspect(job.keyspace, job.name)
        link = job.relationship
        mapping = link.mapping if link else None

        try:
            keys = self.validator.validate(schema, job.columns, parent_schema, mapping)
            columns = self.validator.insert_columns(schema, job.columns, mapping)
            types = {name: schema[name]["type"] for name in job.columns}
            generator = DataGenerator(types, job.columns, keys, job.count)
            self.validator.check_capacity(
                generator.key_capacity, job.count, keys, mapping, link.maximum if link else None
            )
        except ValueError as exc:
            self.log.error("validation_failed", target=job.qualified_name, reason=str(exc))
            raise

        omitted = sorted(schema.keys() - set(columns))
        if omitted:
            self.log.warning("columns_omitted", target=job.qualified_name, columns=omitted)
        self.log.info(
            "table_validated", target=job.qualified_name, primary_key=keys, max_rows=job.count
        )
        return PreparedTable(job, schema, columns, generator)


@dataclass(kw_only=True)
class TableWriter:
    session: Any
    health: HealthMonitor
    settings: dict
    metrics: MetricsCollector
    relationships: RelationshipManager
    log: Any

    def write_child(self, table: PreparedTable, parents: list[dict]) -> None:
        """Use confirmed parent keys to determine the actual child count."""
        rule = table.job.relationship
        plan = self.relationships.plan(parents, rule.mapping, rule.minimum, rule.maximum)
        self.log.info(
            "children_planned",
            target=table.job.qualified_name,
            confirmed_parents=len(parents),
            zero_children=len(parents) - len(plan.groups),
            requested=plan.count,
        )
        self.write_table(table, plan.count, plan.groups)

    def write_table(self, table: PreparedTable, count: int, groups=None) -> list[dict]:
        job = table.job
        log = self.log.bind(keyspace=job.keyspace, table=job.name)
        batch_size = self.settings["batch_size"]
        confirmed = []

        with self.metrics.table(job.qualified_name, count, log, batch_size) as stats:
            if count == 0:
                return confirmed
            with self.open_inserter(table, log) as inserter:
                for batch in table.generator.generate_batches(batch_size, groups):
                    result = self.write_batch(inserter, batch, stats, log)
                    if job.children:
                        keys = self.relationships.confirmed_keys(
                            batch, result.inserted_indices, table.generator.keys
                        )
                        confirmed.extend(keys)

        if job.children and len(confirmed) < count:
            log.warning("parents_skipped_for_children", skipped=count - len(confirmed))
        return confirmed

    def open_inserter(self, table: PreparedTable, log) -> DataInserter:
        """Configure the prepared statement and worker pool for one table."""
        return DataInserter(
            self.session,
            table.job.keyspace,
            table.job.name,
            table.insert_columns,
            timeout=self.settings.get("write_timeout", 15),
            concurrency=self.settings["concurrency"],
            logger=log,
        )

    def write_batch(self, inserter: DataInserter, batch, stats, log):
        """Check health before dispatch and measure only the database write."""
        self.health.require_healthy()
        start = monotonic()
        result = inserter.insert_batch(batch, stats.batches + 1)
        elapsed_ms = (monotonic() - start) * 1000
        self.metrics.batch(stats, log, result.counts, result.errors, elapsed_ms)
        return result


def write_tables(jobs, tables: dict[str, PreparedTable], writer: TableWriter) -> None:
    """Change table order here. Each child receives only its own parent's confirmed keys."""
    for root in jobs:
        parent = tables[root.qualified_name]
        confirmed = writer.write_table(parent, root.count)
        for child in root.children:
            writer.write_child(tables[child.qualified_name], confirmed)


if __name__ == "__main__":
    raise SystemExit(main())
