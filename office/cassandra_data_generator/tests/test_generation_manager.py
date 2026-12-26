"""Offline end-to-end tests with the three POC schemas and a fake session."""

import runpy
import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pandas as pd

from cassandra_client import read_yaml
from data_generation.generation_manager import GenerationManager

ROOT = Path(__file__).resolve().parents[1]

# Independent fixtures follow the user-supplied CQL definitions.
SCHEMAS = {
    "table_a": (
        1, 0,
        "id:uuid name:text age:int salary:decimal active:boolean created_at:timestamp "
        "email:text department:text employee_code:bigint experience:smallint "
        "performance_score:float joining_date:date shift_start:time updated_at:timestamp designation:text",
    ),
    "table_b": (
        1, 2,
        "region_id:int category:text measurement:float quantity:bigint status:boolean "
        "recorded_date:date description:text unit_price:decimal total_value:decimal "
        "sample_count:int quality_grade:smallint accuracy:float recorded_time:time "
        "created_at:timestamp reference_id:uuid",
    ),
    "table_c": (
        2, 1,
        "device_id:int location:text recorded_at:timestamp temperature:float priority:smallint "
        "recorded_time:time device_name:text humidity:float pressure:decimal reading_count:bigint "
        "error_count:int operational:boolean installation_date:date session_id:uuid firmware_version:text",
    ),
}


def schema(session, keyspace, table):
    partitions, clusters, definition = SCHEMAS[table]
    rows = []
    for i, token in enumerate(definition.split()):
        name, kind = token.split(":")
        is_key = i < partitions + clusters
        role = "partition_key" if i < partitions else ("clustering" if is_key else "regular")
        rows.append(dict(column_name=name, data_type=kind, is_primary_key=is_key, column_kind=role))
    return pd.DataFrame(rows)


class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.config = deepcopy(read_yaml(ROOT / "config.yaml"))
        self.config["data_insertion"] = {
            "keyspace": "test_01", "batch_size": 37, "concurrency": 3,
            "tables": [dict(table_name=name, config_file=f"table_configs/{name}.yaml", record_count=100)
                       for name in SCHEMAS],
        }
        self.session = Mock()
        self.session.prepare.side_effect = lambda query: query
        self.session.execute.return_value = SimpleNamespace(was_applied=True)
        self.log = Mock()
        self.log.bind.return_value = self.log
        self.manager = GenerationManager(self.session, self.config, self.log, ROOT)
        self.lookup = self.enterContext(patch("data_generation.generation_manager.get_schema", side_effect=schema))
        self.health = self.enterContext(patch("data_generation.generation_manager.is_healthy", return_value=True))

    def test_all_three_tables(self):
        totals = self.manager.run()
        self.assertEqual(totals, dict(inserted=300, conflicts=0, unconfirmed=0))
        self.assertEqual(self.session.prepare.call_count, 3)
        self.assertEqual(self.health.call_count, 9)
        self.assertEqual(self.lookup.call_count, 3)
        for name, (p, c, _) in SCHEMAS.items():
            rows = [call.args[1] for call in self.session.execute.call_args_list
                    if f'"{name}"' in call.args[0]]
            self.assertEqual(len(rows), 100)
            self.assertTrue(all(len(r) == 15 for r in rows))
            self.assertEqual(len({r[:p + c] for r in rows}), 100)
            self.assertTrue(all(None not in r[:p + c] for r in rows))

    def test_late_schema_error_prevents_every_write(self):
        self.config["data_insertion"]["tables"][-1]["config_file"] = "table_configs/table_a.yaml"
        with self.assertRaisesRegex(ValueError, "table_c"):
            self.manager.run()
        self.session.prepare.assert_not_called()
        self.session.execute.assert_not_called()

    def test_stop_at_batch_boundary(self):
        self.health.side_effect = [True, False]
        with self.assertRaisesRegex(RuntimeError, "health"):
            self.manager.run()
        self.assertEqual(self.session.execute.call_count, 37)

    def test_failure_reports_partial_batch(self):
        self.config["data_insertion"]["concurrency"] = 1
        ok = SimpleNamespace(was_applied=True)
        self.session.execute.side_effect = [ok] * 35 + [SimpleNamespace(was_applied=False), TimeoutError()]
        with self.assertRaisesRegex(RuntimeError, "incomplete batch"):
            self.manager.run()
        self.assertEqual(self.session.execute.call_count, 37)
        self.assertEqual(self.log.exception.call_args.kwargs["inserted"], 35)
        self.assertEqual(self.log.exception.call_args.kwargs["conflicts"], 1)
        self.assertEqual(self.log.exception.call_args.kwargs["unconfirmed"], 1)

    def test_main_uses_public_services(self):
        with (
            patch("cassandra_client.lifecycle_manager.get_session", return_value=self.session),
            patch("cassandra_client.health_monitor.is_healthy", return_value=True),
            patch("data_generation.generation_manager.run_generation") as run,
        ):
            runpy.run_module("main", run_name="__main__")
            run.assert_called_once_with(self.session)
