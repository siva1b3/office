"""Run orchestration and the CLI composition root."""

import argparse
import sys

from cassandra_client.client import CassandraClient
from core.config import ConfigManager
from observability.log_context import LogContext
from observability.log_events import Event
from observability.log_sanitizer import LogSanitizer
from observability.logging_manager import LoggingManager
from observability.metrics_collector import MetricsCollector
from observability.run_summary import RunSummary

from .config_loader import TableConfigLoader
from .config_validator import TableConfigValidator
from .generation_planner import GenerationPlanner
from .relationship_manager import RelationshipManager
from .table_executor import TableExecutor


class GenerationManager:
    def __init__(self, planner, executor, relationships, log, metrics):
        self.planner = planner
        self.executor = executor
        self.metrics = metrics
        self.relationships = relationships
        self.log = log

    def run(self, jobs, preflight_only=False):
        plans = self.planner.preflight(jobs)
        self.metrics.set_plan(plans)
        self.log.info(Event.PREFLIGHT, **self.metrics.plan)
        if preflight_only:
            return
        for parent, children in plans:
            confirmed = self.executor.execute(parent)
            for child in children:
                link = self.relationships.prepare_child_generation_plan(confirmed, child.job)
                actual = self.planner.resize_child(child, parent, link.count)
                self.executor.execute(actual, link.groups)


class Application:
    """Wire a fresh set of services for every invocation. Own CLI exit codes."""

    def __init__(self, client_factory=CassandraClient, stream=None):
        self.client_factory = client_factory
        self.stream = stream or sys.stderr

    def main(self, argv=None):
        parser = argparse.ArgumentParser(description="Generate synthetic Cassandra data")
        parser.add_argument("--config", help="Main YAML file (overrides CASSANDRA_CONFIG)")
        parser.add_argument(
            "--preflight", action="store_true", help="Validate against live schemas without inserts"
        )
        args = parser.parse_args(argv)
        context = LogContext()
        try:
            config = ConfigManager(args.config)
            logs = LoggingManager(config.data["logging"], context, self.stream)
        except (ValueError, OSError, OverflowError) as exc:
            with LoggingManager({"format": "json"}, context, self.stream) as fallback:
                fallback.get_logger("startup").error(
                    Event.FAILED,
                    stage="configuration",
                    **LogSanitizer.failure(exc, include_reason=True),
                )
            return 1
        with logs:
            return self.run(config, logs, args.preflight)

    def run(self, config, logs, preflight_only=False):
        log = logs.get_logger("run")
        metrics = MetricsCollector()
        summary = RunSummary(logs.context, metrics, config.summary_dir)
        mode = "preflight" if preflight_only else "write"
        log.info(Event.START, mode=mode)
        stage = "configuration"
        details = {}
        try:
            loader = TableConfigLoader(config.data, config.path.parent)
            jobs = loader.load_jobs()
            stage = "connect"
            with self.client_factory(config.data, logs) as client:
                stage = "generation" if not preflight_only else "preflight"
                manager = self._manager(client, loader, metrics, logs, config.data["logging"])
                manager.run(jobs, preflight_only)
                stage = "shutdown"
        except KeyboardInterrupt:
            status, code = "interrupted", 130
            details = {"stage": stage}
        except Exception as exc:
            status, code = "failed", 1
            details = {
                "stage": stage,
                **LogSanitizer.failure(exc, include_reason=stage == "configuration"),
            }
        else:
            partial = metrics.totals["conflicts"] or metrics.totals["unconfirmed"]
            status, code = ("partial", 2) if partial else ("success", 0)
        return summary.publish(log, status, mode, code, logs.sanitizer.clean(details))

    @staticmethod
    def _manager(client, loader, metrics, logs, options):
        planner = GenerationPlanner(client, TableConfigValidator(), logs.get_logger("planner"))
        executor = TableExecutor(client, loader, metrics, logs.get_logger("executor"), options)
        relationships = RelationshipManager(logs.get_logger("relationships"))
        return GenerationManager(
            planner, executor, relationships, logs.get_logger("generation"), metrics
        )
