from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Relationship:
    minimum: int
    maximum: int
    mapping: dict[str, str]


@dataclass(frozen=True)
class TableJob:
    keyspace: str
    name: str
    path: Path | None
    count: int  # Before parent results are known, a child's count is an upper bound.
    columns: dict
    relationship: Relationship | None = None
    children: tuple["TableJob", ...] = ()

    @property
    def qualified_name(self):
        return f"{self.keyspace}.{self.name}"
