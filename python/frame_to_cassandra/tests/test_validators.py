import unittest

import pandas as pd

from ..core.validators import between, missing, nonnegative


class ValidatorTests(unittest.TestCase):
    def test_pandas_nulls(self):
        for value in (None, pd.NA, pd.NaT, float("nan")):
            self.assertTrue(missing(value))

    def test_valid_values(self):
        for value in (False, 0, "", [], (1, 2), [1, 2], {}, {"USB"}):
            self.assertFalse(missing(value))

    def test_ranges(self):
        validate = between(0, 5)
        validate(0)
        validate(5)
        with self.assertRaises(ValueError):
            validate(6)
        with self.assertRaises(ValueError):
            nonnegative(-1)
