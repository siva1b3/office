import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from cassandra_client.data_inserter import CassandraDataInserter, BatchResult


class InserterTests(unittest.TestCase):
    def test_prepare_once_bind_order_and_detect_failures(self):
        session = Mock()
        session.execute.side_effect = [
            SimpleNamespace(was_applied=True), SimpleNamespace(was_applied=False),
            TimeoutError("timed out")
        ]
        rows = [{"msg": "don't inline me", "id": i} for i in range(3)]
        with CassandraDataInserter(session, "test", 'a"b', ["id", "msg"], 15, 1, Mock()) as writer:
            result = writer.insert_batch(rows)
        self.assertEqual(result, BatchResult(1, 1, 1))
        session.prepare.assert_called_once_with(
            'INSERT INTO "test"."a""b" ("id", "msg") VALUES (?, ?) IF NOT EXISTS'
        )
        session.execute.assert_any_call(session.prepare.return_value, (0, "don't inline me"), timeout=15)
