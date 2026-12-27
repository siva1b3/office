from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pandas import DataFrame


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


@dataclass(frozen=True)
class ChildPlan:
    # One group per contributing parent, even if the parent has 100 children.
    groups: list[tuple[dict, int]]
    count: int


@dataclass
class BatchResult:
    inserted: int = 0
    conflicts: int = 0
    unconfirmed: int = 0
    inserted_indices: list[int] = field(default_factory=list, repr=False)
    errors: dict[str, int] = field(default_factory=dict)

    @property
    def counts(self):
        return dict(inserted=self.inserted, conflicts=self.conflicts, unconfirmed=self.unconfirmed)


@dataclass
class TablePlan:
    job: TableJob
    schema: "DataFrame"
    columns: dict
    keys: tuple
