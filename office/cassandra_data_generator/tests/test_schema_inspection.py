from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

from schema_inspection import SchemaInspector


class SchemaTest(TestCase):
    def test_reads_key(self):
        session = Mock()
        session.execute.return_value = [
            SimpleNamespace(
                column_name="id",
                type="uuid",
                kind="partition_key",
                position=0,
                clustering_order="none",
            )
        ]
        schema = SchemaInspector(session).inspect("k", "t")
        self.assertTrue(schema["id"]["is_primary_key"])

    def test_missing_table(self):
        session = Mock()
        session.execute.return_value = []
        with self.assertRaises(ValueError):
            SchemaInspector(session).inspect("k", "missing")
