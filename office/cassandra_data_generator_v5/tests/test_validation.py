from unittest import TestCase

from validation import ConfigValidator, SchemaValidator


class ValidationTest(TestCase):
    def test_missing_settings(self):
        with self.assertRaises(ValueError):
            ConfigValidator().validate({})

    def test_primary_key(self):
        schema = {"id": {"kind": "partition_key", "type": "uuid"}}
        validator = SchemaValidator()
        self.assertEqual(validator.validate(schema, {"id": {}}), ("id",))
        with self.assertRaises(ValueError):
            validator.validate(schema, {"id": {"null_percentage": 10}})
