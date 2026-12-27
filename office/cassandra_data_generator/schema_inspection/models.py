from dataclasses import dataclass


@dataclass(frozen=True)
class Column:
    name: str
    data_type: str
    kind: str
    position: int
    clustering_order: str

    @property
    def is_key(self):
        return self.kind in ("partition_key", "clustering")
