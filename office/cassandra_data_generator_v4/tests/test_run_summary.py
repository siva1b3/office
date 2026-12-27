import json
import unittest
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import yaml

from core.config import ConfigManager
from data_generation.generation_manager import Application
from observability.log_context import LogContext
from observability.metrics_collector import MetricsCollector
from observability.run_summary import RunSummary
from tests.test_generation_manager import schema


class SummaryTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        root = Path(__file__).resolve().parents[1]
        config = ConfigManager.read_yaml(root / "config.yaml")
        config["logging"]["format"] = "json"
        config["data_insertion"]["tables"] = [
            dict(
                table_name="test_01.table_d",
                config_file=str(root / "table_configs/table_d.yaml"),
                record_count=2,
            )
        ]
        self.path = self.folder / "run.yaml"
        self.path.write_text(yaml.safe_dump(config))
        self.stream = StringIO()
        self.factory = MagicMock()
        self.client = self.factory.return_value.__enter__.return_value
        self.client.get_schema.side_effect = schema
        self.session = self.client.session
        self.app = Application(self.factory, self.stream)

    def run_cli(self, expected, *args):
        self.assertEqual(self.app.main(["--config", str(self.path), *args]), expected)
        events = [json.loads(line) for line in self.stream.getvalue().splitlines()]
        self.assertEqual(len({e["run_id"] for e in events}), 1)
        self.assertEqual(events[-1]["exit_code"], expected)
        self.factory.return_value.__exit__.assert_called_once()
        reports = list((self.folder / "reports").glob("*"))
        self.assertEqual(len(reports), 1)
        report = json.loads(reports[0].read_text())
        self.assertEqual(report["run_id"], events[-1]["run_id"])
        return report

    def test_disabled(self):
        summary = RunSummary(LogContext(), MetricsCollector())
        self.assertIsNone(summary.save(summary.build("success", "write")))

    def test_success(self):
        self.session.execute.return_value = SimpleNamespace(was_applied=True)
        report = self.run_cli(0)
        self.assertEqual(report["inserted"], 2)
        self.assertEqual(report["status"], "success")

    def test_preflight_no_inserts(self):
        report = self.run_cli(0, "--preflight")
        self.assertEqual(report["mode"], "preflight")
        self.session.prepare.assert_not_called()
        self.session.execute.assert_not_called()

    def test_partial_exit(self):
        self.session.execute.side_effect = [
            TimeoutError("private"),
            SimpleNamespace(was_applied=False),
        ]
        report = self.run_cli(2)
        self.assertNotIn("private", self.stream.getvalue())
        self.assertEqual(
            (report["status"], report["conflicts"], report["unconfirmed"]), ("partial", 1, 1)
        )

    def test_failure(self):
        self.client.get_schema.side_effect = TimeoutError("private")
        report = self.run_cli(1)
        self.assertEqual(report["status"], "failed")
        self.assertNotIn("private", str(report))

    def test_interrupted(self):
        self.client.get_schema.side_effect = KeyboardInterrupt
        self.assertEqual(self.run_cli(130)["status"], "interrupted")

    def test_summary_write_error_reported(self):
        with patch.object(RunSummary, "save", side_effect=OSError("disk full")):
            self.assertEqual(self.app.main(["--config", str(self.path), "--preflight"]), 1)
        self.assertIn("summary_write_failed", self.stream.getvalue())
