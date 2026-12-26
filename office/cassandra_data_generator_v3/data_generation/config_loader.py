"""Resolve the main insertion plan and the selected table files."""

import re
from dataclasses import dataclass
from pathlib import Path

from cassandra_client import config_path, read_yaml


@dataclass(frozen=True)
class Relationship:
    minimum: int
    maximum: int
    mapping: dict[str, str]


@dataclass(frozen=True)
class TableJob:
    keyspace: str
    name: str
    path: Path
    count: int  # Before parent results are known, a child's count is an upper bound.
    columns: dict
    relationship: Relationship | None = None
    children: tuple["TableJob", ...] = ()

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
        targets = set()
        return [self._job(entry, targets) for entry in self.tables]

    def _job(self, entry, targets, parent_count=None):
        child = parent_count is not None
        required = {"table_name", "config_file"}
        required.update({"records_per_parent", "column_mapping"} if child else {"record_count"})
        optional = set() if child else {"children"}
        if not isinstance(entry, dict) or not required <= entry.keys() <= required | optional:
            raise ValueError(f"Expected {sorted(required)}, optional {sorted(optional)}")

        name = entry["table_name"]
        keyspace, table = split_target(name)
        if name in targets:
            raise ValueError(f"Duplicate table {name}")
        targets.add(name)
        path = self.base_dir / label(entry["config_file"], "config_file")
        data = read_yaml(path)
        if set(data) != {"columns"} or not isinstance(data["columns"], dict):
            raise ValueError(f"{path} requires a columns mapping only")

        if child:
            relation = self._relationship(name, entry)
            return TableJob(keyspace, table, path, parent_count * relation.maximum,
                            data["columns"], relation)

        count = positive(entry["record_count"], f"{name}.record_count")
        children = entry.get("children", [])
        if not isinstance(children, list):
            raise ValueError(f"{name}.children must be a list")
        if not data["columns"]:
            raise ValueError(f"{path} requires a nonempty columns mapping")
        jobs = tuple(self._job(child_entry, targets, count) for child_entry in children)
        return TableJob(keyspace, table, path, count, data["columns"], children=jobs)

    @staticmethod
    def _relationship(name, entry):
        bounds = entry["records_per_parent"]
        if not isinstance(bounds, dict) or set(bounds) != {"min", "max"}:
            raise ValueError(f"{name}.records_per_parent requires min and max")
        low, high = bounds["min"], bounds["max"]
        if type(low) is not int or type(high) is not int or not 0 <= low <= high:
            raise ValueError(f"{name}.records_per_parent requires integers 0 <= min <= max")
        mapping = entry["column_mapping"]
        if not isinstance(mapping, dict) or not mapping:
            raise ValueError(f"{name}.column_mapping must be a nonempty mapping")
        for source, target in mapping.items():
            label(source, f"{name} parent column")
            label(target, f"{name} child column")
        if len(set(mapping.values())) != len(mapping):
            raise ValueError(f"{name} requires distinct child column names")
        return Relationship(low, high, mapping)
