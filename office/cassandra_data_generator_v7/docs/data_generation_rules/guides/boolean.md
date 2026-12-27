# Boolean

**Applies to** `boolean`  
**Example file** `examples/boolean.yaml`

Use this category for flags. The true percentage describes only rows that have a value.

## Choose a generator

| Generator | Behavior |
|---|---|
| `random` | Split populated rows into true and false groups, then shuffle their positions. |
| `fixed` | Reuse the supplied value for all populated rows. |

## Parameters

| Parameter | Used by | Default or requirement | Meaning |
|---|---|---|---|
| `generator` | All | `random` | Select a method from the generator table. |
| `true_percentage` | random | 50 | Percentage of non-null rows set to true, from 0 to 100. The remainder are false. |
| `fixed_value` | fixed | Required | Use the unquoted YAML boolean true or false. |
| `null_percentage` | All | 0 | Percentage of all rows that receive a missing value. Omit this field on a primary key. |

Only use fields supported by the selected generator. Reject unknown fields, duplicate YAML keys and incompatible values. Required fields still apply when the null percentage is 100. The column names below are examples. Choose one rule block for each column you want to describe.

## How to count and validate values

- Percentages range from 0 to 100. Calculate each category’s share of the row count, round down, then give leftover rows to the largest fractional remainders. Resolve ties in the order listed. Shuffle the assigned row positions. The order is null, then non-null. For 100 rows and 5% nulls, generate 5 missing and 95 populated values.
- Omit `null_percentage` on every partition or clustering key. Reject nulls in key values.
- First assign nulls. Split the populated rows using the same rounding rule, with true before false for a tie. For 1,000 total rows, 10% nulls and 70% true, the result is 100 nulls, 630 true and 270 false.
- Use `true_percentage` only with `random`. When all rows are null there are no true or false values.

## Copyable YAML

```yaml
columns:
  active:
    generator: random
    true_percentage: 70
    null_percentage: 10
  verified:
    generator: fixed
    fixed_value: false
```

## Possible outputs

| Example column | Possible values |
|---|---|
| `active` | true, false or null |
| `verified` | false |

## Mistake to avoid

The string `"false"` is text. Use `false` without quotation marks.
