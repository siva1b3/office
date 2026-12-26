import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from cassandra_client import read_yaml
from data_generation.config_loader import TableConfigLoader


class ConfigTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.file = self.base / "rules.yaml"
        self.file.write_text("columns: {id: {generator: uuid}}")
        self.entry = dict(table_name="items", record_count=5, config_file="rules.yaml")
        self.plan = dict(keyspace="demo", batch_size=3, concurrency=2, tables=[self.entry])

    def load(self):
        return TableConfigLoader({"data_insertion": self.plan}, self.base).load_jobs()

    def test_relative_path(self):
        job, = self.load()
        self.assertEqual((job.path, job.count, job.name), (self.file, 5, "items"))

    def test_duplicate_tables(self):
        self.plan["tables"].append(self.entry)
        with self.assertRaisesRegex(ValueError, "Duplicate table"):
            self.load()

    def test_duplicate_yaml_keys(self):
        self.file.write_text("columns: {age: {min: 10, min: 20}}")
        with self.assertRaisesRegex(ValueError, "duplicate YAML key"):
            read_yaml(self.file)

    def test_reject_invalid_count(self):
        for count in [True, -1, 0, 2.5, "4"]:
            self.entry["record_count"] = count
            with self.assertRaises(ValueError):
                self.load()

    def test_missing_config(self):
        self.file.unlink()
        with self.assertRaisesRegex(ValueError, "rules.yaml"):
            self.load()
