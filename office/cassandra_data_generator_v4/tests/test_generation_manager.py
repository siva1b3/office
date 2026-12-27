"""Offline end-to-end tests with the eleven POC schemas and a fake session."""

import runpy
import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

import pandas as pd

from core.config import ConfigManager
from data_generation.config_loader import TableConfigLoader
from data_generation.config_validator import TableConfigValidator
from data_generation.generation_manager import Application, GenerationManager
from data_generation.generation_planner import GenerationPlanner
from data_generation.relationship_manager import RelationshipManager
from data_generation.table_executor import TableExecutor
from observability.metrics_collector import MetricsCollector

ROOT = Path(__file__).resolve().parents[1]

# Independent fixtures follow the user-supplied CQL definitions.
SCHEMAS = {
    "table_a": (
        1,
        0,
        "id:uuid name:text age:int salary:decimal active:boolean created_at:timestamp "
        "email:text department:text employee_code:bigint experience:smallint "
        "performance_score:float joining_date:date shift_start:time updated_at:timestamp designation:text",
    ),
    "table_b": (
        1,
        2,
        "region_id:int category:text measurement:float quantity:bigint status:boolean "
        "recorded_date:date description:text unit_price:decimal total_value:decimal "
        "sample_count:int quality_grade:smallint accuracy:float recorded_time:time "
        "created_at:timestamp reference_id:uuid",
    ),
    "table_c": (
        2,
        1,
        "device_id:int location:text recorded_at:timestamp temperature:float priority:smallint "
        "recorded_time:time device_name:text humidity:float pressure:decimal reading_count:bigint "
        "error_count:int operational:boolean installation_date:date session_id:uuid firmware_version:text",
    ),
    "table_d": (1, 0, "id:uuid latitude:text longitude:text"),
    "table_e": (1, 0, "id:uuid source_location:text destination_location:text"),
}


CHILD_SCHEMAS = {
    "table_a_child_01": (1, 1, "employee_id:uuid child_id:uuid skill:text proficiency:smallint"),
    "table_a_child_02": (
        1,
        1,
        "parent_employee_id:uuid child_id:uuid training_title:text completed:boolean",
    ),
    "table_b_child_01": (
        3,
        1,
        "parent_region_id:int product_category:text original_measurement:float "
        "child_id:uuid sample_value:float sample_label:text",
    ),
    "table_b_child_02": (
        3,
        1,
        "region_ref:int category_ref:text measurement_ref:float "
        "child_id:uuid review_status:text review_note:text",
    ),
    "table_c_child_01": (
        3,
        1,
        "sensor_id:int sensor_location:text reading_at:timestamp "
        "child_id:uuid alert_type:text severity:smallint",
    ),
    "table_c_child_02": (
        3,
        1,
        "source_device_id:int source_location:text source_recorded_at:timestamp "
        "child_id:uuid diagnostic_code:text passed:boolean",
    ),
}


def schema(keyspace, table):
    partitions, clusters, definition = (SCHEMAS | CHILD_SCHEMAS)[table]
    rows = []
    for i, token in enumerate(definition.split()):
        name, kind = token.split(":")
        is_key = i < partitions + clusters
        role = "partition_key" if i < partitions else ("clustering" if is_key else "regular")
        rows.append(dict(column_name=name, data_type=kind, is_primary_key=is_key, column_kind=role))
    return pd.DataFrame(rows)


class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.config = deepcopy(ConfigManager.read_yaml(ROOT / "config.yaml"))
        self.config["data_insertion"] = {
            "batch_size": 37,
            "concurrency": 3,
            "tables": [
                dict(
                    table_name=f"test_01.{name}",
                    config_file=f"table_configs/{name}.yaml",
                    record_count=100,
                )
                for name in SCHEMAS
            ],
        }
        self.session = Mock()
        self.session.prepare.side_effect = lambda query: query
        self.session.execute.return_value = SimpleNamespace(was_applied=True)
        self.log = Mock()
        self.log.bind.return_value = self.log
        self.client = Mock(session=self.session)
        self.lookup = self.client.get_schema
        self.lookup.side_effect = schema
        self.health = self.client.is_healthy
        self.health.return_value = True
        self.relationships = RelationshipManager(self.log)

    def run_jobs(self):
        loader = TableConfigLoader(self.config, ROOT)
        metrics = MetricsCollector()
        planner = GenerationPlanner(self.client, TableConfigValidator(), self.log)
        executor = TableExecutor(self.client, loader, metrics, self.log, {})
        manager = GenerationManager(planner, executor, self.relationships, self.log, metrics)
        manager.run(loader.load_jobs())
        return metrics.totals

    def test_all_five_tables(self):
        totals = self.run_jobs()
        self.assertEqual(totals, dict(inserted=500, conflicts=0, unconfirmed=0))
        self.assertEqual(self.session.prepare.call_count, 5)
        self.assertEqual(self.health.call_count, 15)
        self.assertEqual(self.lookup.call_count, 5)
        for name, (p, c, definition) in SCHEMAS.items():
            rows = [
                call.args[1]
                for call in self.session.execute.call_args_list
                if f'"{name}"' in call.args[0]
            ]
            self.assertEqual(len(rows), 100)
            self.assertTrue(all(len(r) == len(definition.split()) for r in rows))
            self.assertEqual(len({r[: p + c] for r in rows}), 100)
            self.assertTrue(all(None not in r[: p + c] for r in rows))

    def test_late_schema_error_prevents_every_write(self):
        self.config["data_insertion"]["tables"][-1]["config_file"] = "table_configs/table_a.yaml"
        with self.assertRaisesRegex(ValueError, r"test_01[.]table_e"):
            self.run_jobs()
        self.session.prepare.assert_not_called()
        self.session.execute.assert_not_called()

    def test_stop_at_batch_boundary(self):
        self.health.side_effect = [True, False]
        with self.assertRaisesRegex(RuntimeError, "health"):
            self.run_jobs()
        self.assertEqual(len(self.session.execute.call_args_list), 37)

    def test_failure_reports_partial_batch(self):
        self.config["data_insertion"]["concurrency"] = 1
        ok = SimpleNamespace(was_applied=True)
        self.session.execute.side_effect = (
            [ok] * 35 + [SimpleNamespace(was_applied=False), TimeoutError()] + [ok] * 463
        )
        self.assertEqual(self.run_jobs(), dict(inserted=498, conflicts=1, unconfirmed=1))
        self.assertEqual(len(self.session.execute.call_args_list), 500)
        self.assertEqual(self.log.warning.call_args.kwargs["status"], "partial")

    def test_main_delegates_exit_code(self):
        with patch.object(Application, "main", return_value=2) as main:
            with self.assertRaises(SystemExit) as result:
                runpy.run_module("main", run_name="__main__")
            self.assertEqual(result.exception.code, 2)
            main.assert_called_once_with()

    def test_same_table_routes_to_each_keyspace(self):
        self.config["data_insertion"]["tables"] = [
            dict(
                table_name=f"{ks}.table_d", config_file="table_configs/table_d.yaml", record_count=2
            )
            for ks in ("alpha", "beta")
        ]
        self.assertEqual(self.run_jobs()["inserted"], 4)
        self.assertEqual(
            self.lookup.call_args_list, [call("alpha", "table_d"), call("beta", "table_d")]
        )
        for ks, prepared in zip(
            ("alpha", "beta"), self.session.prepare.call_args_list, strict=True
        ):
            self.assertIn(f'INSERT INTO "{ks}"."table_d"', prepared.args[0])
            self.log.bind.assert_any_call(keyspace=ks, table="table_d")
        self.session.set_keyspace.assert_not_called()

    def configure_families(self, count=3, children=2):
        plan = ConfigManager.read_yaml(ROOT / "config.yaml")["data_insertion"]
        plan.update(batch_size=2, concurrency=1)
        for table in plan["tables"]:
            table["record_count"] = count
            for child in table.get("children", []):
                child["records_per_parent"] = dict(min=children, max=children)
        self.config["data_insertion"] = plan
        return plan["tables"]

    def rows(self, name):
        return [c.args[1] for c in self.session.execute.call_args_list if f'"{name}"' in c.args[0]]

    def test_six_children_and_composite_parent_keys(self):
        tables = self.configure_families()
        tables[0]["children"][0]["table_name"] = "other.table_a_child_01"
        self.assertEqual(self.run_jobs()["inserted"], 51)
        self.assertEqual(self.lookup.call_count, 11)
        self.assertIn('"other"."table_a_child_01"', self.session.prepare.call_args_list[1].args[0])
        for child, (width, _, _) in CHILD_SCHEMAS.items():
            parent = child.split("_child")[0]
            expected = [r[:width] for r in self.rows(parent) for _ in range(2)]
            records = self.rows(child)
            self.assertEqual([r[:width] for r in records], expected)
            self.assertEqual(len({r[: width + 1] for r in records}), 6)

    def test_only_confirmed_parents_and_continue_after_child_timeout(self):
        tables = self.configure_families(count=4, children=2)
        del tables[1:]
        ok = SimpleNamespace(was_applied=True)
        conflict = SimpleNamespace(was_applied=False)
        self.session.execute.side_effect = [conflict, ok, TimeoutError(), ok, TimeoutError()] + [
            ok
        ] * 7
        self.assertEqual(self.run_jobs(), dict(inserted=9, conflicts=1, unconfirmed=2))
        parents = self.rows("table_a")
        for child in ("table_a_child_01", "table_a_child_02"):
            self.assertEqual(
                [r[0] for r in self.rows(child)], [parents[i][0] for i in (1, 1, 3, 3)]
            )

    def test_zero_children_and_all_conflicts(self):
        tables = self.configure_families(children=0)
        self.assertEqual(self.run_jobs()["inserted"], 15)
        self.assertEqual(self.session.prepare.call_count, 5)
        tables = self.configure_families(children=2)
        del tables[1:]
        self.session.execute.return_value = SimpleNamespace(was_applied=False)
        self.assertEqual(self.run_jobs()["conflicts"], 3)
        self.assertEqual(self.session.prepare.call_count, 6)

    def test_invalid_late_child_stops_all_writes(self):
        tables = self.configure_families()
        del tables[2]["children"][1]["column_mapping"]["recorded_at"]
        with self.assertRaisesRegex(ValueError, "complete parent primary key"):
            self.run_jobs()
        self.session.prepare.assert_not_called()
        self.session.execute.assert_not_called()

    def test_drawn_counts_drive_child_quotas_across_parent_boundaries(self):
        tables = self.configure_families(count=3)
        tables[:] = [tables[1]]
        tables[0]["children"] = tables[0]["children"][1:]
        tables[0]["children"][0]["records_per_parent"] = {"min": 0, "max": 100}
        self.relationships.rng = Mock()
        self.relationships.rng.randint.side_effect = [3, 0, 7]
        self.assertEqual(self.run_jobs()["inserted"], 13)
        parents = self.rows("table_b")
        children = self.rows("table_b_child_02")
        self.assertEqual([r[:3] for r in children], [parents[0][:3]] * 3 + [parents[2][:3]] * 7)
        self.assertEqual(sum(r[-1] is None for r in children), 1)


class DriverEncodingTests(unittest.TestCase):
    """Fake only the database boundary. Use the installed driver's CQL codecs."""

    def test_cli_all_schemas_and_types(self):
        import io
        import json
        import re
        from tempfile import TemporaryDirectory

        import yaml
        from cassandra import cqltypes as c

        codecs = {
            t.typename: t
            for t in (
                c.UUIDType,
                c.UTF8Type,
                c.Int32Type,
                c.LongType,
                c.ShortType,
                c.BooleanType,
                c.FloatType,
                c.DecimalType,
                c.TimestampType,
                c.SimpleDateType,
                c.TimeType,
            )
        }
        seen = set()
        targets = set()

        def query(statement, params=None, timeout=None):
            if "system.local" in statement:
                return SimpleNamespace(one=lambda: ("ok",))
            if "system_schema.columns" in statement:
                keyspace, table = params
                return [
                    SimpleNamespace(
                        keyspace_name=keyspace,
                        table_name=table,
                        column_name=r.column_name,
                        type=r.data_type,
                        kind=r.column_kind,
                        position=i,
                        clustering_order="none",
                    )
                    for i, r in enumerate(schema(keyspace, table).itertuples())
                ]
            table = re.findall(r'"([^"]+)"', statement)[1]
            targets.add(table)
            types = dict(token.split(":") for token in (SCHEMAS | CHILD_SCHEMAS)[table][2].split())
            columns = re.findall(r'"([^"]+)"', statement)[2:]
            for column, value in zip(columns, params, strict=True):
                if value is not None:
                    kind = types[column]
                    codecs[kind].serialize(value, 4)
                    seen.add(kind)
            return SimpleNamespace(was_applied=True)

        config = ConfigManager.read_yaml(ROOT / "config.yaml")
        config["logging"]["format"] = "json"
        config["data_insertion"]["concurrency"] = 1
        for entry in config["data_insertion"]["tables"]:
            entry["record_count"] = 4
            for target in [entry, *entry.get("children", [])]:
                target["config_file"] = str(ROOT / target["config_file"])
                if "records_per_parent" in target:
                    target["records_per_parent"] = {"min": 2, "max": 2}
        with (
            TemporaryDirectory() as folder,
            patch("cassandra_client.lifecycle_manager.Cluster") as cluster,
        ):
            path = Path(folder) / "config.yaml"
            path.write_text(yaml.safe_dump(config))
            session = cluster.return_value.connect.return_value
            session.prepare.side_effect = lambda text: text
            session.execute.side_effect = query
            stream = io.StringIO()
            code = Application(stream=stream).main(["--config", str(path)])
            self.assertEqual(code, 0, stream.getvalue())
            events = [json.loads(line) for line in stream.getvalue().splitlines()]
            self.assertEqual(len({event["run_id"] for event in events}), 1)
            self.assertEqual(events[-1]["inserted"], 68)
            self.assertEqual(targets, set(SCHEMAS) | set(CHILD_SCHEMAS))
            self.assertEqual(seen, set(codecs))
            cluster.return_value.shutdown.assert_called_once()
