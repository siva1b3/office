"""Plan inherited values and counts. This module never generates or writes rows."""

from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class ChildPlan:
    # One group per contributing parent, even if the parent has 100 children.
    groups: list[tuple[dict, int]]
    count: int


class RelationshipManager:
    def __init__(self, logger, rng=None):
        self.log = logger
        self.rng = rng or Random()

    @staticmethod
    def get_child_tables(parent_job):
        return parent_job.children

    def get_child_record_count(self, child_job):
        rule = child_job.relationship
        return self.rng.randint(rule.minimum, rule.maximum)

    @staticmethod
    def extract_parent_key(parent_record, primary_keys):
        return {name: parent_record[name] for name in primary_keys}

    @staticmethod
    def map_parent_values(parent_key, column_mapping):
        return {target: parent_key[source] for source, target in column_mapping.items()}

    def prepare_child_generation_plan(self, confirmed_keys, child_job):
        groups = []
        total = 0
        for key in confirmed_keys:
            count = self.get_child_record_count(child_job)
            if count:
                inherited = self.map_parent_values(key, child_job.relationship.mapping)
                groups.append((inherited, count))
                total += count
        self.log.info("children_planned", target=child_job.qualified_name,
                      confirmed_parents=len(confirmed_keys), zero_children=len(confirmed_keys) - len(groups),
                      requested=total)
        return ChildPlan(groups, total)
