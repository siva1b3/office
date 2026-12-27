from unittest import TestCase

from relationship_management import RelationshipManager


class RelationshipTest(TestCase):
    def test_confirmed_parents_only(self):
        manager = RelationshipManager()
        keys = manager.confirmed_keys([{"id": 1}, {"id": 2}], [1], ["id"])
        plan = manager.plan(keys, {"id": "employee_id"}, 2, 2)
        self.assertEqual(plan.groups, [({"employee_id": 2}, 2)])
