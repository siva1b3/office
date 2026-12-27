from dataclasses import dataclass


@dataclass(frozen=True)
class ChildPlan:
    # One group per contributing parent, even if the parent has 100 children.
    groups: list[tuple[dict, int]]
    count: int
