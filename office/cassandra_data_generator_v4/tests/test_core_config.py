import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import yaml

from core.config import ConfigManager
from core.exceptions import ConfigurationError


class ConfigManagerTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.file = Path(directory.name) / "config.yaml"
        self.data = ConfigManager.read_yaml(Path(__file__).resolve().parents[1] / "config.yaml")

    def write(self):
        self.file.write_text(yaml.safe_dump(self.data), encoding="utf-8")

    def test_environment_override_and_fresh_settings(self):
        self.write()
        with patch.dict(os.environ, {"CASSANDRA_CONFIG": str(self.file)}):
            first = ConfigManager()
            self.assertEqual(first.summary_dir, self.file.parent / "reports")
            self.data["logging"]["summary_dir"] = None
            self.write()
            self.assertIsNone(ConfigManager().summary_dir)
            self.assertIsNotNone(first.summary_dir)

    def test_invalid_settings(self):
        for group, name, value in [
            ("health", "timeout", 0),
            ("schema", "timeout", float("nan")),
            ("logging", "progress_every", True),
            ("logging", "slow_batch_ms", -3),
            ("logging", "summary_dir", []),
            ("cassandra", "port", 65536),
            ("cassandra", "contact_points", []),
            ("cassandra", "initial_attempts", 1.5),
        ]:
            with self.subTest(field=name):
                previous = self.data[group][name]
                self.data[group][name] = value
                self.write()
                with self.assertRaises(ConfigurationError):
                    ConfigManager(self.file)
                self.data[group][name] = previous

    def test_duplicate_keys(self):
        self.file.write_text("logging: {}\nlogging: {}\n")
        with self.assertRaisesRegex(ConfigurationError, "duplicate YAML key"):
            ConfigManager(self.file)
