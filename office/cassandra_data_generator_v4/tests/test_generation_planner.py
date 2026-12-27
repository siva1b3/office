import unittest
from dataclasses import replace
from unittest.mock import Mock

from core.models import TableJob
from data_generation.generation_planner import GenerationPlanner


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.validator = Mock()
        self.validator.validate.return_value = ({}, ("id",))
        self.inspector = Mock()
        self.inspector.get_schema.return_value = ["id"]
        self.planner = GenerationPlanner(self.inspector, self.validator, Mock())
        self.child = TableJob("ks", "child", None, 20, {})
        self.root = TableJob("ks", "root", None, 10, {}, children=(self.child,))

    def test_validate_parent_before_child(self):
        [(parent, [child])] = self.planner.preflight([self.root])
        self.assertEqual(
            self.validator.validate.call_args_list[0].args, (parent.schema, self.root, None)
        )
        self.assertEqual(
            self.validator.validate.call_args_list[1].args,
            (child.schema, self.child, parent.schema),
        )

    def test_recalculate_quotas_only_for_changed_positive_size(self):
        [(parent, [child])] = self.planner.preflight([self.root])
        self.validator.reset_mock()
        self.assertIs(self.planner.resize_child(child, parent, 20), child)
        self.assertEqual(self.planner.resize_child(child, parent, 0).job.count, 0)
        self.validator.validate.assert_not_called()
        self.planner.resize_child(child, parent, 7)
        self.validator.validate.assert_called_once_with(
            child.schema, replace(self.child, count=7), parent.schema
        )
        self.assertEqual(child.job.count, 20)

    def test_schema_failure_aborts_plan(self):
        self.inspector.get_schema.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            self.planner.preflight([self.root])
        self.validator.validate.assert_not_called()
