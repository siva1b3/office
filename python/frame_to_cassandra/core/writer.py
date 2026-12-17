"""Insert-only Cassandra writes using explicit serializer fields."""

from dataclasses import dataclass, field
from itertools import batched

import pandas as pd
from cassandra.cluster import Session
from cassandra.query import UNSET_VALUE

from .exceptions import FieldError
from .serializer import Serializer


@dataclass(frozen=True)
class Issue:
    position: int  # dataframe.iloc[position] works even with repeated index labels
    index: object
    column: str | None
    reason: str


@dataclass
class WriteReport:
    inserted: int = 0
    existing: int = 0
    rejected: list[Issue] = field(default_factory=list)
    failed: list[Issue] = field(default_factory=list)
    skipped_fields: list[Issue] = field(default_factory=list)


def _insert_sql(keyspace: str, table: str, columns: tuple[str, ...]) -> str:
    for name in (keyspace, table, *columns):
        if not isinstance(name, str) or not name.isascii() or not name.isidentifier():
            raise ValueError(f"Invalid Cassandra identifier: {name!r}")
    names = ", ".join(f'"{name}"' for name in columns)
    markers = ", ".join("?" for _ in columns)
    return f'INSERT INTO "{keyspace}"."{table}" ({names}) VALUES ({markers}) IF NOT EXISTS'


def insert_dataframe(
    session: Session,
    dataframe: pd.DataFrame,
    serializer: type[Serializer],
    *,
    keyspace: str | None = None,
    concurrency: int = 16,
    chunk_size: int = 500,
) -> WriteReport:
    """Target a keyspace per write without changing the shared session."""
    if keyspace is None:
        keyspace = session.keyspace
    if not keyspace:
        raise ValueError("Pass keyspace= when the session has no default keyspace")
    if concurrency < 1 or chunk_size < 1:
        raise ValueError("concurrency and chunk_size must be positive")
    if not dataframe.columns.is_unique:
        raise ValueError("DataFrame contains duplicate column names")

    report = WriteReport()
    columns = tuple(serializer.fields)
    sql = _insert_sql(keyspace, serializer.table, columns)
    statement = None
    seen = set()
    rows = enumerate(dataframe.itertuples(index=True, name=None))

    for chunk in batched(rows, chunk_size):
        locations, parameters = [], []
        for position, (index, *cells) in chunk:
            warnings = []
            row = dict(zip(dataframe.columns, cells, strict=True))
            try:
                values = serializer.serialize(row, warnings=warnings)
            except FieldError as exc:
                report.rejected.append(Issue(position, index, exc.column, exc.reason))
                continue

            # Keep the first valid row per key deterministic across concurrent writes.
            key = tuple(values[name] for name in serializer.primary_key)
            if key in seen:
                report.rejected.append(Issue(position, index, None, "duplicate primary key"))
                continue
            seen.add(key)
            for warning in warnings:
                report.skipped_fields.append(Issue(position, index, warning.column, warning.reason))
            locations.append((position, index))
            parameters.append(tuple(values.get(name, UNSET_VALUE) for name in columns))

        if not parameters:
            continue
        if statement is None:
            statement = session.prepare(sql)
        results = session.execute_concurrent_with_args(
            statement, parameters, concurrency=concurrency, raise_on_first_error=False
        )
        for (position, index), (success, result) in zip(locations, results, strict=True):
            if not success:
                report.failed.append(Issue(position, index, None, f"{type(result).__name__}: {result}"))
            elif result.was_applied:
                report.inserted += 1
            else:
                report.existing += 1
    return report
