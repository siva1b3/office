import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from cassandra_client.data_inserter import CassandraDataInserter
from core.models import BatchResult


class InserterTests(unittest.TestCase):
    def test_prepare_once_bind_order_and_detect_failures(self):
        session = Mock()
        session.execute.side_effect = [
            SimpleNamespace(was_applied=True),
            SimpleNamespace(was_applied=False),
            TimeoutError("timed out"),
        ]
        rows = [{"msg": "don't inline me", "id": i} for i in range(3)]
        with CassandraDataInserter(session, "test", 'a"b', ["id", "msg"], 15, 1, Mock()) as writer:
            result = writer.insert_batch(rows)
        self.assertEqual(result, BatchResult(1, 1, 1, [0], {"TimeoutError": 1}))
        session.prepare.assert_called_once_with(
            'INSERT INTO "test"."a""b" ("id", "msg") VALUES (?, ?) IF NOT EXISTS'
        )
        session.execute.assert_any_call(
            session.prepare.return_value, (0, "don't inline me"), timeout=15
        )

    def test_result_indices_identify_only_applied_inputs(self):
        session = Mock()

        def write(statement, params, timeout):
            if params[0] == 1:
                raise TimeoutError()
            return SimpleNamespace(was_applied=params[0] in (2, 4))

        session.execute.side_effect = write
        with CassandraDataInserter(session, "k", "t", ["id"], 10, 3, Mock()) as writer:
            result = writer.insert_batch([{"id": i} for i in range(5)])
        self.assertEqual(result.inserted_indices, [2, 4])
        self.assertEqual(result.counts, dict(inserted=2, conflicts=2, unconfirmed=1))
