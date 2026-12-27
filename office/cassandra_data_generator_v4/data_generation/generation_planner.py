from dataclasses import replace

from core.models import TablePlan
from observability.log_events import Event
from observability.log_sanitizer import LogSanitizer


class GenerationPlanner:
    """Check every job before any session.prepare or write."""

    def __init__(self, inspector, validator, log):
        self.inspector = inspector
        self.validator = validator
        self.log = log

    def _inspect(self, job, parent_schema=None):
        schema = self.inspector.get_schema(job.keyspace, job.name)
        try:
            columns, keys = self.validator.validate(schema, job, parent_schema)
        except Exception as exc:
            self.log.error(
                Event.VALIDATION_FAILED,
                target=job.qualified_name,
                **LogSanitizer.failure(exc, include_reason=True),
            )
            raise
        self.log.info(
            Event.VALIDATED,
            target=job.qualified_name,
            max_rows=job.count,
            columns=len(schema),
            primary_key=keys,
        )
        return TablePlan(job, schema, columns, keys)

    def preflight(self, jobs):
        plans = []
        for job in jobs:
            parent = self._inspect(job)
            children = [self._inspect(child, parent.schema) for child in job.children]
            plans.append((parent, children))
        return plans

    def resize_child(self, child, parent, count):
        # An upper bound was checked during preflight. Quotas need the actual total.
        if count == child.job.count:
            return child
        job = replace(child.job, count=count)
        if not count:
            return replace(child, job=job)
        columns, keys = self.validator.validate(child.schema, job, parent.schema)
        return TablePlan(job, child.schema, columns, keys)
