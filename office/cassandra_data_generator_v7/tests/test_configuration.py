from pathlib import Path
from unittest import TestCase

from configuration import ConfigManager


class ConfigurationTest(TestCase):
    def test_defaults(self):
        jobs = ConfigManager(Path(__file__).resolve().parents[1] / "config.yaml").load_jobs()
        self.assertEqual(len(jobs), 5)
        self.assertEqual(sum(len(j.children) for j in jobs), 6)

    def test_missing_file(self):
        with self.assertRaises(ValueError):
            ConfigManager("missing-config.yaml")
