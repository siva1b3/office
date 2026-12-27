from random import Random

from .child_record_planner import ChildRecordPlanner
from .column_mapper import ColumnMapper
from .parent_key_extractor import ParentKeyExtractor


class RelationshipManager:
    def __init__(self, rng=None):
        self.planner = ChildRecordPlanner(rng or Random())

    def confirmed_keys(self, rows, indices, keys):
        return ParentKeyExtractor.extract(rows, indices, keys)

    def plan(self, parents, mapping, minimum, maximum):
        return self.planner.plan(parents, ColumnMapper(mapping), minimum, maximum)
