import unittest

from observability.log_sanitizer import LogSanitizer


class SanitizerTests(unittest.TestCase):
    def test_nested_fields_and_non_mutation(self):
        data = {
            "password": "abc",
            "nested": [{"access_token": "abc", "api-key": "abc"}],
            "params": ["abc"],
            "row": {"id": "abc"},
            "rows": 13,
        }
        clean = LogSanitizer().clean(data)
        self.assertNotIn("abc", str(clean))
        self.assertEqual(clean["rows"], 13)
        self.assertEqual(data["password"], "abc")

    def test_text_and_control_characters(self):
        for value in (
            "Authorization: Bearer PRIVATE",
            "password='PRIVATE TEXT'",
            "cql://admin:PRIVATE@host:9042",
            "api_key=PRIVATE\nnext",
        ):
            result = LogSanitizer().clean(value)
            self.assertNotIn("PRIVATE", result)
            self.assertNotIn("\n", result)
            self.assertIn("[REDACTED]", result)

    def test_exception_text_omitted(self):
        try:
            raise RuntimeError("sensitive payload")
        except RuntimeError as exc:
            details = LogSanitizer.failure(exc)
        self.assertNotIn("sensitive", str(details))
        self.assertIn("origin", details)
