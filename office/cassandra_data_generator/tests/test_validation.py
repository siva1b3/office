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

    def test_composite_keys_required_but_regular_columns_optional(self):
        schema = {
            "device_id": {"kind": "partition_key", "type": "int"},
            "location": {"kind": "partition_key", "type": "text"},
            "recorded_at": {"kind": "clustering", "type": "timestamp"},
            "temperature": {"kind": "regular", "type": "float"},
        }
        validator = SchemaValidator()
        rules = {"device_id": {}, "location": {}, "recorded_at": {}}
        self.assertEqual(validator.validate(schema, rules), tuple(rules))
        for key in rules:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                validator.validate(schema, {k: {} for k in rules if k != key})
        with self.assertRaisesRegex(ValueError, "unknown_field"):
            validator.validate(schema, {**rules, "unknown_field": {}})

    def test_inherited_key_is_inserted_without_a_rule(self):
        uuid = {"kind": "partition_key", "type": "uuid"}
        child = {
            "employee_id": uuid,
            "child_id": {"kind": "clustering", "type": "uuid"},
            "skill": {"kind": "regular", "type": "text"},
        }
        validator = SchemaValidator()
        mapping = {"id": "employee_id"}
        rules = {"child_id": {}}
        keys = validator.validate(child, rules, {"id": uuid}, mapping)
        self.assertEqual(validator.insert_columns(child, rules, mapping), keys)
        self.assertEqual(keys, ("employee_id", "child_id"))
        with self.assertRaisesRegex(ValueError, "employee_id"):
            validator.validate(child, {**rules, "employee_id": {}}, {"id": uuid}, mapping)
