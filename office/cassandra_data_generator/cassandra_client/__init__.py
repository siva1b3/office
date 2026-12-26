"""Shared YAML and logging helpers. Importing the package starts no services."""

import os
from functools import lru_cache
from pathlib import Path

import yaml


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


def read_yaml(path):
    try:
        with Path(path).open(encoding="utf-8") as stream:
            config = yaml.load(stream, Loader=StrictLoader)
        if not isinstance(config, dict):
            raise ValueError("Expected a YAML mapping")
        return config
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def config_path():
    default = Path(__file__).resolve().parents[1] / "config.yaml"
    return Path(os.getenv("CASSANDRA_CONFIG", str(default))).resolve()


@lru_cache(maxsize=1)
def load_config():
    return read_yaml(config_path())


def get_logger(name):
    from observability.logging_manager import LoggingManager

    LoggingManager.configure_once(**load_config()["logging"])
    return LoggingManager.get_logger(name)
