# Timestamp

**Applies to** `timestamp`  
**Example file** `examples/timestamp.yaml`

Use a UTC instant when both date and time matter. V1 supports millisecond precision.

## Choose a generator

| Generator | Behavior |
|---|---|
| `random` | Choose uniformly among all eligible milliseconds between the two bounds. |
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
- Quote every date or time literal. Use `YYYY-MM-DDTHH:MM:SSZ or YYYY-MM-DDTHH:MM:SS.sssZ` for range bounds, list members and fixed values.
- Use a valid calendar date, a 24-hour clock and the UTC suffix Z. Years range from 0001 to 9999. Omitted milliseconds mean .000. Compare parsed UTC instants.
- Both bounds are inclusive. Reject reversed ranges. When both bounds are equal, every populated row has that value. A list can contain repeated selections across different rows.

## Copyable YAML

```yaml
columns:
  created_at:
    generator: random
    min: "2026-01-01T00:00:00Z"
    max: "2026-12-31T23:59:59.999Z"
    null_percentage: 5
  scheduled_at:
    generator: choice
    values: ["2026-03-01T09:00:00Z", "2026-03-02T09:00:00Z"]
  imported_at:
    generator: fixed
    fixed_value: "2026-06-01T12:00:00Z"
```

## Possible outputs

| Example column | Possible values |
|---|---|
| `created_at` | `2026-05-17T10:15:30.125Z` or null |
| `scheduled_at` | `2026-03-01T09:00:00Z` or `2026-03-02T09:00:00Z` |
| `imported_at` | `2026-06-01T12:00:00Z` |

## Mistake to avoid

Reject `"2026-06-01T12:00:00"` because it does not specify UTC. Add Z only if the given time is already UTC.
