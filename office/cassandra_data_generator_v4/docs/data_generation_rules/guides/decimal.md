# Decimal

**Applies to** `decimal`  
**Example file** `examples/decimal.yaml`

Use exact base-10 values for money and prices. Quote decimal literals in YAML so the parser preserves every digit. Parse them directly as decimal values. Whole-number YAML integers are also safe.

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
| `values` | choice | Required | Nonempty list of distinct decimal values. Choose uniformly with replacement. No null entries. |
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
- Use quoted decimal strings or integers for all bounds, choices and fixed values. Reject unquoted fractional YAML numbers. Preserve the requested scale using exact decimal arithmetic.
- Every explicit value must fit the chosen number of decimal places without rounding. Use 0 for whole-number increments. For 1.00 through 1.02 at two places, the eligible values are 1.00, 1.01 and 1.02.

## Copyable YAML

```yaml
columns:
  unit_price:
    generator: random
    min: "10.00"
    max: "50.00"
    decimal_places: 2
    null_percentage: 10
    zero_percentage: 5
    outliers:
      percentage: 5
      min: "1.00"
      max: "75.00"
  fee:
    generator: choice
    values: ["0.99", "1.49", "2.99"]
  tax_rate:
    generator: fixed
    fixed_value: "0.075"
    decimal_places: 3
```

## Possible outputs

| Example column | Possible values |
|---|---|
| `unit_price` | 24.80 normal, 0.00 forced, 68.75 outlier, or null |
| `fee` | 0.99, 1.49 or 2.99 |
| `tax_rate` | 0.075 |

## Mistake to avoid

A configured value of 1.235 needs at least three decimal places. With two places, reject the rule instead of rounding silently.
