# Floating-point

**Applies to** `float`  
**Example file** `examples/float.yaml`

Use approximate numbers for readings and scores. The requested decimal places describe how values are generated. A stored 32-bit float can differ slightly from the generated value.

## Choose a generator

| Generator | Behavior |
|---|---|
| `random` | Choose uniformly among eligible values spaced by the selected decimal increment. |
| `choice` | Pick one item from the list for each populated row. |
| `fixed` | Reuse the supplied value for all populated rows. |

## Parameters

| Parameter | Used by | Default or requirement | Meaning |
|---|---|---|---|
| `generator` | All | `random` | Select a method from the generator table. |
| `min` | random | Required | Lowest allowed normal value, inclusive. |
| `max` | random | Required | Highest allowed normal value, inclusive. |
| `decimal_places` | All | 2 | Non-negative whole number of digits after the decimal point. A value of 2 means increments of 0.01. |
| `zero_percentage` | random | Omitted | Optional target share of all rows forced to zero. Omission allows naturally drawn zeros. |
| `outliers` | random | Omitted | Optional block. When present, provide all three fields below. |
| `outliers.percentage` | random | Required in block | Percentage of all rows outside the normal range. |
| `outliers.min` | random | Required in block | Inclusive outer lower bound. |
| `outliers.max` | random | Required in block | Inclusive outer upper bound. |
| `values` | choice | Required | Nonempty list of distinct finite numbers. Choose uniformly with replacement. No null entries. |
| `fixed_value` | fixed | Required | One valid value of this type for every non-null row. |
| `null_percentage` | All | 0 | Percentage of all rows that receive a missing value. Omit this field on a primary key. |

Only use fields supported by the selected generator. Reject unknown fields, duplicate YAML keys and incompatible values. Required fields still apply when the null percentage is 100. The column names below are examples. Choose one rule block for each column you want to describe.

## How to count and validate values

- Percentages range from 0 to 100. Calculate each category’s share of the row count, round down, then give leftover rows to the largest fractional remainders. Resolve ties in the order listed. Shuffle the assigned row positions. The order is null, zero, outlier, then normal. Only `random` supports zero and outlier quotas. For other generators use null and non-null only.
- The three special percentages must total at most 100. They use disjoint rows. At 10% nulls, 5% zeros and 5% outliers, 1,000 rows contain 100 nulls, 50 zeros, 50 outliers and 800 normal values.
- When `zero_percentage` is present, reserve zero for that quota and exclude it from the other pools. An explicit 0 forbids zero in random generation. When omitted, zero can occur naturally in a range.
- Normal values include both bounds. Outliers come from the outer interval with the entire normal interval removed. For a normal range of 10–20 and outer bounds of 1–30, only values below 10 or above 20 qualify. Set one outer bound equal to its matching normal bound for one-sided outliers.
- Require `outliers.min ≤ min ≤ max ≤ outliers.max` when the block is present. Reject any requested category with no eligible values. Negative numbers are allowed through the range.
- Omit `null_percentage` on partition and clustering keys. Never generate null key components.
- Use finite numeric YAML values. Reject overflow, NaN and infinity. Evaluate category membership at generation precision. Avoid ranges whose distinct values collapse to the same 32-bit float.
- Every explicit value must fit the chosen number of decimal places without rounding. Use 0 for whole-number increments. For 1.00 through 1.02 at two places, the eligible values are 1.00, 1.01 and 1.02.

## Copyable YAML

```yaml
columns:
  temperature:
    generator: random
    min: 15.0
    max: 35.0
    decimal_places: 1
    null_percentage: 10
    zero_percentage: 5
    outliers:
      percentage: 5
      min: -5.0
      max: 50.0
  rating:
    generator: choice
    values: [1.5, 2.5, 4.5]
  calibration:
    generator: fixed
    fixed_value: 0.25
```

## Possible outputs

| Example column | Possible values |
|---|---|
| `temperature` | 23.4 normal, 0.0 forced, −2.5 outlier, or null |
| `rating` | 1.5, 2.5 or 4.5 |
| `calibration` | 0.25 |

## Mistake to avoid

A configured value of 1.235 needs at least three decimal places. With two places, reject the rule instead of rounding silently.
