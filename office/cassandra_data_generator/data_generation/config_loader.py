"""Resolve the main insertion plan and the selected table files."""

from dataclasses import dataclass
from pathlib import Path

from cassandra_client import config_path, read_yaml


@dataclass(frozen=True)
class TableJob:
    name: str
    path: Path
    count: int
    columns: dict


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
        extras = plan.keys() - {"keyspace", "batch_size", "concurrency", "write_timeout", "tables"}
        if extras:
            raise ValueError(f"Unknown data_insertion settings: {sorted(extras)}")
        self.keyspace = label(plan.get("keyspace"), "keyspace")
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
            name = label(entry["table_name"], "table_name")
            if name in names:
                raise ValueError(f"Duplicate table {name}")
            names.add(name)
            count = positive(entry["record_count"], f"{name}.record_count")
            path = self.base_dir / label(entry["config_file"], "config_file")
            data = read_yaml(path)
            if set(data) != {"columns"} or not isinstance(data["columns"], dict) or not data["columns"]:
                raise ValueError(f"{path} requires a nonempty columns mapping only")
            jobs.append(TableJob(name, path, count, data["columns"]))
        return jobs
