"""Shared configuration and logging helpers; no services start on import."""

import os
from functools import lru_cache
from pathlib import Path

import yaml


@lru_cache(maxsize=1)
def load_config():
    default_path = Path(__file__).resolve().parents[1] / "config.yaml"
    path = Path(os.getenv("CASSANDRA_CONFIG", str(default_path)))
    with path.open(encoding="utf-8") as file:
        config = yaml.safe_load(file)
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a YAML mapping")
    return config


def get_logger(name):
    from observability.logging_manager import LoggingManager

    LoggingManager.configure_once(**load_config()["logging"])
    return LoggingManager.get_logger(name)
