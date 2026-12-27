from dataclasses import dataclass, field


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
