from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

from data_insertion import DataInserter


class InsertTest(TestCase):
    def test_outcomes(self):
        session = Mock()
        session.execute.side_effect = [
            SimpleNamespace(was_applied=True),
            SimpleNamespace(was_applied=False),
            TimeoutError(),
        ]
        with DataInserter(session, "k", "t", ["id"], concurrency=1) as writer:
            result = writer.insert_batch([{"id": i} for i in range(3)])
        self.assertEqual(result.inserted_indices, [0])
        self.assertEqual(result.counts, {"inserted": 1, "conflicts": 1, "unconfirmed": 1})
