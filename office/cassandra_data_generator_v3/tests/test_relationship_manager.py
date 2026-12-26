import unittest
from pathlib import Path
from unittest.mock import Mock

from cassandra_client import read_yaml
from data_generation.config_loader import TableConfigLoader
from data_generation.relationship_manager import RelationshipManager


class RelationshipTests(unittest.TestCase):
    def setUp(self):
        folder = Path(__file__).resolve().parents[1] / "docs/data_generation_rules/examples"
        example = read_yaml(folder / "parent_child_relationships.yaml")
        self.parent, = TableConfigLoader(example, folder).load_jobs()
        self.rng = Mock()
        self.manager = RelationshipManager(Mock(), self.rng)

    def test_zero_and_inclusive_upper_bound(self):
        self.rng.randint.side_effect = [0, 3, 1]
        child, _ = self.manager.get_child_tables(self.parent)
        keys = [{"id": i} for i in range(3)]
        plan = self.manager.prepare_child_generation_plan(keys, child)
        self.assertEqual(plan.count, 4)
        self.assertEqual(plan.groups, [({"employee_id": 1}, 3), ({"employee_id": 2}, 1)])
        self.rng.randint.assert_called_with(0, 3)

    def test_empty_parent_set(self):
        plan = self.manager.prepare_child_generation_plan([], self.parent.children[0])
        self.assertEqual((plan.groups, plan.count), ([], 0))
        self.rng.randint.assert_not_called()

    def test_reordered_mapping_and_unmodified_values(self):
        row = dict(region_id=5, category="office", measurement=3.5, other="discard")
        key = self.manager.extract_parent_key(row, ("region_id", "category", "measurement"))
        self.assertNotIn("other", key)
        values = self.manager.map_parent_values(key, {"measurement": "m", "region_id": "r",
                                                       "category": "c"})
        self.assertEqual(values, dict(r=5, c="office", m=3.5))
