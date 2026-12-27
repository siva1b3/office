# Date

**Applies to** `date`  
**Example file** `examples/date.yaml`

Use a calendar date when the time of day is irrelevant.

## Choose a generator

| Generator | Behavior |
|---|---|
| `random` | Choose uniformly among all eligible calendar days between the two bounds. |
| `choice` | Pick one item from the list for each populated row. |
| `fixed` | Reuse the supplied value for all populated rows. |

## Parameters

| Parameter | Used by | Default or requirement | Meaning |
|---|---|---|---|
| `generator` | All | `random` | Select a method from the generator table. |
| `min` | random | Required | Lowest allowed value, inclusive. |
| `max` | random | Required | Highest allowed value, inclusive. |
| `values` | choice | Required | Nonempty list of distinct valid quoted values. Choose uniformly with replacement. No null entries. |
| `fixed_value` | fixed | Required | One valid value of this type for every non-null row. |
| `null_percentage` | All | 0 | Percentage of all rows that receive a missing value. Omit this field on a primary key. |

Only use fields supported by the selected generator. Reject unknown fields, duplicate YAML keys and incompatible values. Required fields still apply when the null percentage is 100. The column names below are examples. Choose one rule block for each column you want to describe.

## How to count and validate values

- Percentages range from 0 to 100. Calculate each category’s share of the row count, round down, then give leftover rows to the largest fractional remainders. Resolve ties in the order listed. Shuffle the assigned row positions. The order is null, then non-null. For 100 rows and 5% nulls, generate 5 missing and 95 populated values.
- Omit `null_percentage` on every partition or clustering key. Reject nulls in key values.
- Quote every date or time literal. Use `YYYY-MM-DD` for range bounds, list members and fixed values.
- Days must exist on the calendar. Leap days are valid in leap years. V1 accepts years 0001–9999.
- Both bounds are inclusive. Reject reversed ranges. When both bounds are equal, every populated row has that value. A list can contain repeated selections across different rows.

## Copyable YAML

```yaml
columns:
  joining_date:
    generator: random
    min: "2020-01-01"
    max: "2025-12-31"
    null_percentage: 5
  billing_date:
    generator: choice
    values: ["2026-01-01", "2026-02-01"]
  cutoff_date:
    generator: fixed
    fixed_value: "2026-03-31"
```

## Possible outputs

| Example column | Possible values |
|---|---|
| `joining_date` | `2023-08-17` or null |
| `billing_date` | `2026-01-01` or `2026-02-01` |
| `cutoff_date` | `2026-03-31` |

## Mistake to avoid

Reject `"2025-02-29"` because 2025 is not a leap year.
