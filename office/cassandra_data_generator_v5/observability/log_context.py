from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4


@dataclass(frozen=True)
class LogContext:
    """Pass this value to each component, including background threads."""

    run_id: str = field(default_factory=lambda: str(uuid4()))
    started_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    def fields(self, component):
        return {"run_id": self.run_id, "component": component}
