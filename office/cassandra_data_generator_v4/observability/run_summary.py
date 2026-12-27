import json
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from .log_events import Event
from .log_sanitizer import LogSanitizer


class RunSummary:
    """Persist one complete report per run, without rows or query text."""

    def __init__(self, context, metrics, directory=None):
        self.context = context
        self.metrics = metrics
        self.directory = Path(directory) if directory else None

    def build(self, status, mode, **details):
        return dict(
            run_id=self.context.run_id,
            started_at=self.context.started_at,
            finished_at=datetime.now(UTC).isoformat(),
            status=status,
            mode=mode,
            **self.metrics.snapshot(),
            **details,
        )

    def save(self, report):
        if self.directory is None:
            return None
        self.directory.mkdir(parents=True, exist_ok=True)
        target = self.directory / f"run-{self.context.run_id}.json"
        tmp = None
        try:
            with NamedTemporaryFile(
                mode="w", encoding="utf-8", delete=False, dir=self.directory
            ) as fp:
                tmp = Path(fp.name)
                json.dump(report, fp, indent=2, allow_nan=False)
                fp.write("\n")
            tmp.replace(target)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
        return target

    def publish(self, log, status, mode, code, details):
        report = self.build(status, mode, **details)
        try:
            path = self.save(report)
        except (OSError, ValueError) as exc:
            log.error(Event.SUMMARY_FAILED, **LogSanitizer.failure(exc))
            path = None
            if code == 0:
                code = 1
        fields = {k: v for k, v in report.items() if k not in ("tables", "run_id")}
        fields.update(
            summary_path=str(path) if path else None,
            exit_code=code,
            tables_started=len(self.metrics.tables),
            partial=status == "partial",
        )
        if status == "failed":
            log.error(Event.FAILED, **fields)
        elif status == "interrupted":
            log.warning(Event.INTERRUPTED, **fields)
        else:
            emit = log.warning if code else log.info
            emit(Event.FINISH, **fields)
        return code
