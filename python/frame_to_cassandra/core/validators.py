"""Validators raise ValueError on a business rule violation."""

import pandas as pd


def missing(value) -> bool:
    # pd.isna on a list would produce an array of booleans.
    return pd.api.types.is_scalar(value) and bool(pd.isna(value))


def nonnegative(value):
    if value < 0:
        raise ValueError("must be nonnegative")


def between(low, high):
    def validate(value):
        if not low <= value <= high:
            raise ValueError(f"must be between {low} and {high}")

    return validate
