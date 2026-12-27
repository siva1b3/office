import re
import traceback
from collections.abc import Mapping
from pathlib import Path


class LogSanitizer:
    """Defense in depth. Never pass rows, CQL parameters or driver text to the logger."""

    PRIVATE = frozenset(
        {
            "password",
            "passwd",
            "token",
            "secret",
            "api_key",
            "authorization",
            "credentials",
            "params",
            "parameters",
            "payload",
            "row",
            "rows_data",
            "values",
        }
    )
    ASSIGNMENT = re.compile(
        r"(?i)\b([\w.-]*(?:password|passwd|token|secret|api[_-]?key|authorization))"
        r"""(\s*[:=]\s*)(?:bearer\s+)?(?:"[^"]*"|'[^']*'|[^\s,;]+)"""
    )
    URL = re.compile(r"(://)[^/@\s]+@")

    def clean(self, value):
        if isinstance(value, Mapping):
            return {
                k: "[REDACTED]" if self._private(k) else self.clean(v) for k, v in value.items()
            }
        if isinstance(value, (tuple, list)):
            return [self.clean(x) for x in value]
        if isinstance(value, str):
            value = self.URL.sub(r"\1[REDACTED]@", value)
            return (
                self.ASSIGNMENT.sub(r"\1\2[REDACTED]", value)
                .replace("\n", "\\n")
                .replace("\r", "\\r")[:1024]
            )
        return value

    def _private(self, key):
        name = str(key).lower().replace("-", "_")
        return name in self.PRIVATE or name.endswith(("_token", "_password", "_secret", "_api_key"))

    def __call__(self, logger, method, event):
        return self.clean(event)

    @staticmethod
    def failure(exc, include_reason=False):
        details = {"error_type": type(exc).__name__}
        frames = traceback.extract_tb(exc.__traceback__)
        if frames:
            last = frames[-1]
            details["origin"] = f"{Path(last.filename).name}:{last.name}:{last.lineno}"
        if include_reason and isinstance(exc, ValueError):
            details["reason"] = str(exc)
        return details
