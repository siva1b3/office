"""Safe configuration loading and validation for one invocation."""

import os
from math import isfinite
from pathlib import Path

import yaml

from .exceptions import ConfigurationError


class StrictLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        if isinstance(node, yaml.MappingNode):
            seen = set()
            for key_node, _ in node.value:
                key = self.construct_object(key_node)
                if not isinstance(key, str) or not key or key in seen:
                    line = key_node.start_mark.line + 1
                    raise ValueError(f"Invalid or duplicate YAML key {key!r} at line {line}")
                seen.add(key)
        return super().construct_mapping(node, deep=deep)


class ConfigManager:
    @staticmethod
    def read_yaml(path):
        try:
            with Path(path).open(encoding="utf-8") as stream:
                config = yaml.load(stream, Loader=StrictLoader)
            if not isinstance(config, dict):
                raise ValueError("Expected a YAML mapping")
            return config
        except yaml.YAMLError as exc:
            mark = getattr(exc, "problem_mark", None)
            location = f" at line {mark.line + 1}, column {mark.column + 1}" if mark else ""
            raise ConfigurationError(f"{path}: invalid YAML{location}") from exc
        except (OSError, ValueError) as exc:
            raise ConfigurationError(f"{path}: {exc}") from exc

    def __init__(self, path=None):
        default = Path(__file__).resolve().parents[1] / "config.yaml"
        self.path = Path(path or os.getenv("CASSANDRA_CONFIG") or default).resolve()
        self.data = self.read_yaml(self.path)
        self._validate()

    def _validate(self):
        required = {
            "cassandra": (
                "port",
                "connect_timeout",
                "initial_attempts",
                "retry_delay",
                "reconnect_base_delay",
                "reconnect_max_delay",
            ),
            "health": ("interval", "timeout"),
            "schema": ("timeout",),
            "logging": (),
            "data_insertion": (),
        }
        for name, fields in required.items():
            section = self.data.get(name)
            if not isinstance(section, dict):
                raise ConfigurationError(f"Missing {name} mapping")
            for field in fields:
                value = section.get(field)
                if (
                    type(value) not in (int, float)
                    or not isfinite(value)
                    or value < 0
                    or (value == 0 and field != "retry_delay")
                ):
                    raise ConfigurationError(f"Invalid {name}.{field}")
        db = self.data["cassandra"]
        points = db.get("contact_points")
        if (
            not isinstance(points, list)
            or not points
            or not all(isinstance(p, str) and p.strip() for p in points)
        ):
            raise ConfigurationError("Expected a list of Cassandra contact points")
        if (
            type(db["port"]) is not int
            or db["port"] > 65535
            or type(db["initial_attempts"]) is not int
        ):
            raise ConfigurationError("Invalid port or initial_attempts")
        if db["reconnect_base_delay"] > db["reconnect_max_delay"]:
            raise ConfigurationError("reconnect_base_delay exceeds reconnect_max_delay")
        log = self.data["logging"]
        extra = log.keys() - {"level", "format", "progress_every", "summary_dir", "slow_batch_ms"}
        if extra:
            raise ConfigurationError(f"Unsupported logging settings: {sorted(extra)}")
        for key in ("progress_every", "slow_batch_ms"):
            if type(log.get(key, 1)) is not int or log.get(key, 1) < 1:
                raise ConfigurationError(f"logging.{key} must be a positive integer")
        if log.get("summary_dir") is not None and (
            not isinstance(log["summary_dir"], str)
            or not log["summary_dir"].strip()
            or "\x00" in log["summary_dir"]
        ):
            raise ConfigurationError("Invalid logging.summary_dir")

    @property
    def summary_dir(self):
        folder = self.data["logging"].get("summary_dir")
        return self.path.parent / folder if folder else None
