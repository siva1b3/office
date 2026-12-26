"""Resolve the main insertion plan and the selected table files."""

import re
from dataclasses import dataclass
from pathlib import Path

from cassandra_client import config_path, read_yaml


@dataclass(frozen=True)
class TableJob:
    keyspace: str
    name: str
    path: Path
    count: int
    columns: dict

    @property
    def qualified_name(self):
        return f"{self.keyspace}.{self.name}"


def split_target(value):
    """Accept one unambiguous pair of names, exactly as stored in metadata."""
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_]+[.][A-Za-z0-9_]+", value):
        raise ValueError(f"Expected table_name in keyspace.table format, got {value!r}")
    return value.split(".")


def positive(value, field):
    if type(value) is not int or value <= 0:
        raise ValueError(f"{field} must be a positive integer")
    return value


def label(value, field):
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ValueError(f"{field} must be a nonempty string")
    return value


class TableConfigLoader:
    def __init__(self, config, base_dir=None):
        self.base_dir = Path(base_dir) if base_dir else config_path().parent
        plan = config.get("data_insertion")
        if not isinstance(plan, dict):
            raise ValueError("Missing data_insertion mapping")
        extras = plan.keys() - {"batch_size", "concurrency", "write_timeout", "tables"}
        if extras:
            raise ValueError(f"Unknown data_insertion settings: {sorted(extras)}")
        self.batch_size = positive(plan.get("batch_size"), "batch_size")
        self.concurrency = positive(plan.get("concurrency"), "concurrency")
        self.write_timeout = positive(plan.get("write_timeout", 15), "write_timeout")
        self.tables = plan.get("tables")
        if not isinstance(self.tables, list) or not self.tables:
            raise ValueError("tables must be a nonempty list")

    def load_jobs(self):
        names = set()
        jobs = []
        for entry in self.tables:
            required = {"table_name", "config_file", "record_count"}
            if not isinstance(entry, dict) or set(entry) != required:
                raise ValueError(f"Each table requires exactly {sorted(required)}")
            name = entry["table_name"]
            keyspace, table = split_target(name)
            if name in names:
                raise ValueError(f"Duplicate table {name}")
            names.add(name)
            count = positive(entry["record_count"], f"{name}.record_count")
            path = self.base_dir / label(entry["config_file"], "config_file")
            data = read_yaml(path)
            if set(data) != {"columns"} or not isinstance(data["columns"], dict) or not data["columns"]:
                raise ValueError(f"{path} requires a nonempty columns mapping only")
            jobs.append(TableJob(keyspace, table, path, count, data["columns"]))
        return jobs
