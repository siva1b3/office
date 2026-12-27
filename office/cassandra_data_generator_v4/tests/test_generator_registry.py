import unittest
from unittest.mock import Mock

from data_generation.generator_registry import GeneratorRegistry
from data_generation.generators.geographic_coordinate_generator import (
    GeographicCoordinateGenerator,
)
from data_generation.generators.integer_generator import IntegerGenerator


class RegistryTests(unittest.TestCase):
    def test_overrides_are_local(self):
        custom = Mock()
        rule = {"generator": "sequence"}
        self.assertIs(GeneratorRegistry({"int": custom}).build("int", rule, 4), custom.return_value)
        custom.assert_called_once_with("int", rule, 4)
        self.assertIsInstance(GeneratorRegistry().build("int", rule, 4), IntegerGenerator)

    def test_geographic_dispatch(self):
        rule = {"generator": "geographic", "coordinate_type": "longitude"}
        self.assertIsInstance(
            GeneratorRegistry().build("text", rule, 4), GeographicCoordinateGenerator
        )
        with self.assertRaises(ValueError):
            GeneratorRegistry().build("smallint", rule, 4)

    def test_reject_unknown(self):
        with self.assertRaisesRegex(ValueError, "unsupported CQL"):
            GeneratorRegistry().build("unknown", {}, 1)
