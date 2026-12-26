import unittest
from collections import namedtuple
from unittest.mock import Mock, patch

from cassandra_client.schema_inspector import CassandraSchemaInspector

Row = namedtuple(
    "Row", "keyspace_name table_name column_name type kind position clustering_order"
)


class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.session = Mock()
        self.inspector = CassandraSchemaInspector(
            self.session, {"timeout": 5}, Mock()
        )

    def test_composite_key_order(self):
        self.session.execute.return_value = [
            Row("test_01", "table_c", "temperature", "float", "regular", -1, "none"),
            Row("test_01", "table_c", "location", "text", "partition_key", 1, "none"),
            Row("test_01", "table_c", "device_id", "int", "partition_key", 0, "none"),
            Row("test_01", "table_c", "recorded_at", "timestamp", "clustering", 0, "asc"),
        ]
        df = self.inspector.get_schema("test_01", "table_c")
        self.assertEqual(
            df["column_name"].tolist(),
            ["device_id", "location", "recorded_at", "temperature"],
        )
        self.assertEqual(df["is_primary_key"].tolist(), [True, True, True, False])
        self.session.execute.assert_called_once_with(
            self.inspector.QUERY, ("test_01", "table_c"), timeout=5
        )

    def test_missing_table(self):
        self.session.execute.return_value = []
        with self.assertRaises(ValueError):
            self.inspector.get_schema("test_01", "missing")

    def test_database_error_propagates(self):
        self.session.execute.side_effect = RuntimeError("offline")
        with self.assertRaisesRegex(RuntimeError, "offline"):
            self.inspector.get_schema("test_01", "table_a")

    def test_uuid_primary_key(self):
        self.session.execute.return_value = [
            Row("test_01", "table_a", "id", "uuid", "partition_key", 0, "none"),
            Row("test_01", "table_a", "salary", "decimal", "regular", -1, "none"),
        ]
        df = self.inspector.get_schema("test_01", "table_a")
        self.assertEqual(df["data_type"].tolist(), ["uuid", "decimal"])
        self.assertEqual(df["is_primary_key"].tolist(), [True, False])

    def test_two_clustering_columns(self):
        self.session.execute.return_value = [
            Row("test_01", "table_b", "measurement", "float", "clustering", 1, "desc"),
            Row("test_01", "table_b", "region_id", "int", "partition_key", 0, "none"),
            Row("test_01", "table_b", "category", "text", "clustering", 0, "asc"),
        ]
        df = self.inspector.get_schema("test_01", "table_b")
        self.assertEqual(df["column_name"].tolist(), ["region_id", "category", "measurement"])
        self.assertEqual(df["clustering_order"].tolist(), ["none", "asc", "desc"])

    @patch("cassandra_client.schema_inspector.get_logger")
    @patch("cassandra_client.schema_inspector.load_config")
    def test_public_schema_service(self, load_config, get_logger):
        from cassandra_client.schema_inspector import get_schema

        load_config.return_value = {"schema": {"timeout": 5}}
        self.session.execute.return_value = [
            Row("test_01", "table_a", "id", "uuid", "partition_key", 0, "none"),
        ]
        df = get_schema(self.session, "test_01", "table_a")
        self.assertEqual(df["column_name"].tolist(), ["id"])

