"""Compose the eight public packages here. Importing this file performs no I/O."""

import argparse
import os
from functools import partial
from pathlib import Path
from time import monotonic

from cassandra_client import CassandraClient, HealthMonitor
from configuration import ConfigManager
from data_generation import DataGenerator
from data_insertion import DataInserter
from observability import LoggingManager, MetricsCollector
from relationship_management import RelationshipManager
from schema_inspection import SchemaInspector
from validation import ConfigValidator, SchemaValidator


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate synthetic Cassandra data")
    parser.add_argument(
        "--config", default=os.getenv("CASSANDRA_CONFIG") or Path(__file__).with_name("config.yaml")
    )
    parser.add_argument(
        "--preflight", action="store_true", help="Check live schemas without writing rows"
    )
    args = parser.parse_args(argv)
    mode = "preflight" if args.preflight else "write"
    try:
        config = ConfigManager(args.config)
        settings = config.data
        ConfigValidator().validate(settings)
        logging = LoggingManager(settings["logging"])
    except (ValueError, OSError, OverflowError) as exc:
        with LoggingManager({}) as fallback:
            fallback.get_logger("startup").error(
                "run_failed",
                stage="configuration",
                exit_code=1,
                **fallback.failure(exc, include_reason=True),
            )
        return 1

    with logging as logs:
        log = logs.get_logger("run")
        metrics = MetricsCollector(settings["logging"])
        validator = SchemaValidator()
        relationships = RelationshipManager()
        client = CassandraClient(settings["cassandra"], logs.get_logger("connection"))
        log.info("run_started", mode=mode)
        stage = "configuration"
        try:
            jobs = config.load_jobs()
            stage = "connect"
            with (
                client as session,
                HealthMonitor(session, settings["health"], logs.get_logger("health")) as health,
            ):
                stage = "preflight"
                inspector = SchemaInspector(
                    session, settings["schema"]["timeout"], logs.get_logger("schema")
                )
                prepared = preflight(jobs, inspector, validator, log)
                metrics.set_plan(generator.count for _, generator in prepared.values())
                if len({job.keyspace for root in jobs for job in (root, *root.children)}) > 1:
                    log = log.bind(show_keyspace=True)
                log.info("preflight_finished", **metrics.plan)
                if not args.preflight:
                    stage = "write"
                    write = partial(
                        write_table,
                        prepared=prepared,
                        session=session,
                        health=health,
                        settings=settings["data_insertion"],
                        metrics=metrics,
                        relationships=relationships,
                        log=log,
                    )
                    for root in jobs:
                        parents = write(root)
                        for child in root.children:
                            write(child, parents)
                stage = "shutdown"
        except (Exception, KeyboardInterrupt) as exc:
            return metrics.finish(logs, mode, exc, stage)
        return metrics.finish(logs, mode)


def preflight(jobs, inspector, validator, log):
    """Prepare every table before allowing the first insert."""
    prepared = {}
    for root in jobs:
        for job in (root, *root.children):
            schema = inspector.inspect(job.keyspace, job.name)
            link = job.relationship
            mapping = link.mapping if link else None
            parent = prepared[root.qualified_name][0] if link else None
            try:
                keys = validator.validate(schema, job.columns, parent, mapping)
                types = {name: col["type"] for name, col in schema.items()}
                generator = DataGenerator(types, job.columns, keys, job.count)
                validator.check_capacity(
                    generator.key_capacity, job.count, keys, mapping, link.maximum if link else None
                )
            except ValueError as exc:
                log.error("validation_failed", target=job.qualified_name, reason=str(exc))
                raise
            prepared[job.qualified_name] = (schema, generator)
            log.info(
                "table_validated", target=job.qualified_name, primary_key=keys, max_rows=job.count
            )
    return prepared


def write_table(
    job, parents=None, *, prepared, session, health, settings, metrics, relationships, log
):
    schema, generator = prepared[job.qualified_name]
    log = log.bind(keyspace=job.keyspace, table=job.name)
    groups, count = None, job.count
    if job.relationship:
        rule = job.relationship
        plan = relationships.plan(parents, rule.mapping, rule.minimum, rule.maximum)
        groups, count = plan.groups, plan.count
        log.info(
            "children_planned",
            target=job.qualified_name,
            confirmed_parents=len(parents),
            zero_children=len(parents) - len(groups),
            requested=count,
        )

    confirmed = []
    with metrics.table(job.qualified_name, count, log, settings["batch_size"]) as stats:
        if not count:
            return confirmed
        with DataInserter(
            session,
            job.keyspace,
            job.name,
            schema,
            timeout=settings.get("write_timeout", 15),
            concurrency=settings["concurrency"],
            logger=log,
        ) as writer:
            for batch in generator.generate_batches(settings["batch_size"], groups):
                health.require_healthy()
                start = monotonic()
                result = writer.insert_batch(batch, stats.batches + 1)
                metrics.batch(
                    stats, log, result.counts, result.errors, (monotonic() - start) * 1000
                )
                if job.children:
                    confirmed.extend(
                        relationships.confirmed_keys(batch, result.inserted_indices, generator.keys)
                    )
    if job.children and len(confirmed) < count:
        log.warning("parents_skipped_for_children", skipped=count - len(confirmed))
    return confirmed


if __name__ == "__main__":
    raise SystemExit(main())
