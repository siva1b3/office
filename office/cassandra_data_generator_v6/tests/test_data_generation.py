from unittest import TestCase

from data_generation import DataGenerator


class GeneratorTest(TestCase):
    def test_batches(self):
        generator = DataGenerator({"id": "int"}, {"id": {"generator": "sequence"}}, ["id"], 3)
        self.assertEqual(list(generator.generate_batches(2)), [[{"id": 1}, {"id": 2}], [{"id": 3}]])

    def test_invalid_range(self):
        with self.assertRaises(ValueError):
            DataGenerator({"id": "int"}, {"id": {"min": 3, "max": 1}}, ["id"], 1)
