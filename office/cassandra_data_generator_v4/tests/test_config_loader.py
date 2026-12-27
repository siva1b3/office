import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from core.config import ConfigManager
from data_generation.config_loader import TableConfigLoader


class ConfigTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.file = self.base / "rules.yaml"
        self.file.write_text("columns: {id: {generator: uuid}}")
        self.entry = dict(table_name="demo.items", record_count=5, config_file="rules.yaml")
        self.plan = dict(batch_size=3, concurrency=2, tables=[self.entry])

    def load(self):
        return TableConfigLoader({"data_insertion": self.plan}, self.base).load_jobs()

    def test_relative_path(self):
        (job,) = self.load()
        self.assertEqual(job.keyspace, "demo")
        self.assertEqual(job.qualified_name, "demo.items")
        self.assertEqual((job.path, job.count, job.name), (self.file, 5, "items"))

    def test_duplicate_tables(self):
        self.plan["tables"].append(self.entry)
        with self.assertRaisesRegex(ValueError, "Duplicate table"):
            self.load()

    def test_duplicate_yaml_keys(self):
        self.file.write_text("columns: {age: {min: 10, min: 20}}")
        with self.assertRaisesRegex(ValueError, "duplicate YAML key"):
            ConfigManager.read_yaml(self.file)

    def test_reject_invalid_count(self):
        for count in [True, -1, 0, 2.5, "4"]:
            self.entry["record_count"] = count
            with self.assertRaises(ValueError):
                self.load()

    def test_missing_config(self):
        self.file.unlink()
        with self.assertRaisesRegex(ValueError, "rules.yaml"):
            self.load()

    def test_same_table_in_two_keyspaces(self):
        self.plan["tables"].append(dict(self.entry, table_name="other.items"))
        self.assertEqual([job.qualified_name for job in self.load()], ["demo.items", "other.items"])

    def test_reject_legacy_global_keyspace(self):
        self.plan["keyspace"] = "demo"
        with self.assertRaisesRegex(ValueError, "keyspace"):
            self.load()

    def test_reject_malformed_targets(self):
        for value in ("items", ".items", "k.", "a.b.c", "a. b", "k.t;", "", None, 42):
            self.entry["table_name"] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "keyspace.table"):
                self.load()

    def child(self):
        child = dict(
            table_name="other.child",
            config_file="rules.yaml",
            records_per_parent={"min": 0, "max": 100},
            column_mapping={"id": "ref"},
        )
        self.entry["children"] = [child]
        return child

    def test_load_relationship(self):
        self.child()
        (parent,) = self.load()
        (child,) = parent.children
        self.assertEqual(child.qualified_name, "other.child")
        self.assertEqual(child.count, 500)
        self.assertEqual(child.relationship.mapping, {"id": "ref"})

    def test_invalid_relationships(self):
        for changes in [
            dict(records_per_parent={"min": -1, "max": 1}),
            dict(records_per_parent={"min": 1, "max": 0}),
            dict(records_per_parent={"min": False, "max": 1}),
            dict(records_per_parent={"min": 0, "max": 1.2}),
            dict(records_per_parent={"max": 1}),
            dict(column_mapping={}),
            dict(column_mapping={"a": "x", "b": "x"}),
            dict(column_mapping={"a": 5}),
            dict(table_name="demo.items"),
            dict(record_count=1),
            dict(children=[]),
        ]:
            self.child().update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.load()

    def test_child_cannot_also_be_root(self):
        self.child()
        self.plan["tables"].append(
            dict(table_name="other.child", record_count=1, config_file="rules.yaml")
        )
        with self.assertRaisesRegex(ValueError, "Duplicate table"):
            self.load()
