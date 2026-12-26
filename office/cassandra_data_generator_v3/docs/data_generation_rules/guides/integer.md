# Integer

**Applies to** `smallint`, `int`, `bigint`  
**Example file** `examples/integer.yaml`

Use whole numbers for counts, ages, codes or sequence numbers. Choose a sequence when order matters and random values for independent samples.

## Choose a generator

| Generator | Behavior |
|---|---|
| `random` | Draw a whole number uniformly from the eligible range. |
| `choice` | Pick one item from the list for each populated row. |
| `sequence` | Start at the configured integer and add the step for every populated row. |
| `fixed` | Reuse the supplied value for all populated rows. |

## Parameters

| Parameter | Used by | Default or requirement | Meaning |
|---|---|---|---|
| `generator` | All | `random` | Select a method from the generator table. |
| `min` | random | Required | Lowest allowed integer, inclusive. |
| `max` | random | Required | Highest allowed integer, inclusive. |
| `zero_percentage` | random | Omitted | Optional target share of all rows forced to zero. Omission allows naturally drawn zeros. |
| `outliers` | random | Omitted | Optional block. When present, provide all three fields below. |
| `outliers.percentage` | random | Required in block | Percentage of all rows outside the normal range. |
| `outliers.min` | random | Required in block | Inclusive outer lower bound. |
| `outliers.max` | random | Required in block | Inclusive outer upper bound. |
| `values` | choice | Required | Nonempty list of distinct integers. Choose uniformly with replacement. No null entries. |
| `fixed_value` | fixed | Required | One valid value of this type for every non-null row. |
| `start` | sequence | 1 | First integer in the sequence. |
| `step` | sequence | 1 | Nonzero integer increment. Negative steps count down. |
| `null_percentage` | All | 0 | Percentage of all rows that receive a missing value. Omit this field on a primary key. |

Only use fields supported by the selected generator. Reject unknown fields, duplicate YAML keys and incompatible values. Required fields still apply when the null percentage is 100. The column names below are examples. Choose one rule block for each column you want to describe.

## How to count and validate values

- Percentages range from 0 to 100. Calculate each category’s share of the row count, round down, then give leftover rows to the largest fractional remainders. Resolve ties in the order listed. Shuffle the assigned row positions. The order is null, zero, outlier, then normal. Only `random` supports zero and outlier quotas. For other generators use null and non-null only.
- The three special percentages must total at most 100. They use disjoint rows. At 10% nulls, 5% zeros and 5% outliers, 1,000 rows contain 100 nulls, 50 zeros, 50 outliers and 800 normal values.
- When `zero_percentage` is present, reserve zero for that quota and exclude it from the other pools. An explicit 0 forbids zero in random generation. When omitted, zero can occur naturally in a range.
- Normal values include both bounds. Outliers come from the outer interval with the entire normal interval removed. For a normal range of 10–20 and outer bounds of 1–30, only values below 10 or above 20 qualify. Set one outer bound equal to its matching normal bound for one-sided outliers.
- Require `outliers.min ≤ min ≤ max ≤ outliers.max` when the block is present. Reject any requested category with no eligible values. Negative numbers are allowed through the range.
- Omit `null_percentage` on partition and clustering keys. Never generate null key components.
- Check every value, including both endpoints and the final sequence value. The signed ranges are −32,768 to 32,767 for `smallint`, −2,147,483,648 to 2,147,483,647 for `int`, and −9,223,372,036,854,775,808 to 9,223,372,036,854,775,807 for `bigint`.
- A null row does not advance a sequence. For 10 populated values starting at 100 with a step of 2, the last value is 118.

## Copyable YAML

```yaml
columns:
  units_sold:
    generator: random
    min: 10
    max: 100
    null_percentage: 10
    zero_percentage: 5
    outliers:
      percentage: 5
      min: 1
      max: 150
  priority:
    generator: choice
    values: [1, 3, 5]
  ticket_number:
    generator: sequence
    start: 100
    step: 2
  retry_limit:
    generator: fixed
    fixed_value: 3
```

## Possible outputs

| Example column | Possible values |
|---|---|
| `units_sold` | 42 normal, 0 forced, 135 outlier, or null |
| `priority` | 1, 3 or 5 |
| `ticket_number` | 100, 102, 104, … |
| `retry_limit` | 3 |

## Mistake to avoid

A `smallint` sequence starting at 32767 with step 1 cannot produce two populated rows. Reject it before generation.
