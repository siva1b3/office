# Time

**Applies to** `time`  
**Example file** `examples/time.yaml`

Use a clock reading without a calendar date or time zone. V1 generates whole seconds for simplicity.

## Choose a generator

| Generator | Behavior |
|---|---|
| `random` | Choose uniformly among all eligible seconds between the two bounds. |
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
- Quote every date or time literal. Use `HH:MM:SS` for range bounds, list members and fixed values.
- Use 24-hour times from 00:00:00 through 23:59:59. Use one same-day interval. No midnight wrap or timezone suffix.
- Both bounds are inclusive. Reject reversed ranges. When both bounds are equal, every populated row has that value. A list can contain repeated selections across different rows.

## Copyable YAML

```yaml
columns:
  shift_start:
    generator: random
    min: "06:00:00"
    max: "14:00:00"
    null_percentage: 5
  break_time:
    generator: choice
    values: ["10:00:00", "12:30:00"]
  closing_time:
    generator: fixed
    fixed_value: "18:00:00"
```

## Possible outputs

| Example column | Possible values |
|---|---|
| `shift_start` | `09:27:13` or null |
| `break_time` | `10:00:00` or `12:30:00` |
| `closing_time` | `18:00:00` |

## Mistake to avoid

The range from `"22:00:00"` to `"02:00:00"` crosses midnight. V1 rejects it.
