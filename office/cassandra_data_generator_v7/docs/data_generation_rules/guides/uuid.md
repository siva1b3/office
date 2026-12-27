# UUID

**Applies to** `uuid`  
**Example file** `examples/uuid.yaml`

Use UUIDv4 for a freshly generated identifier. Use a fixed UUID when many rows intentionally share an identifier.

## Choose a generator

| Generator | Behavior |
|---|---|
| `uuid` | Generate a new random UUIDv4 for each populated row. |
| `fixed` | Reuse the supplied value for all populated rows. |

## Parameters

| Parameter | Used by | Default or requirement | Meaning |
|---|---|---|---|
| `generator` | All | `uuid` | Select a method from the generator table. |
| `fixed_value` | fixed | Required | A quoted, valid UUID using the 8-4-4-4-12 hexadecimal form. |
| `null_percentage` | All | 0 | Percentage of all rows that receive a missing value. Omit this field on a primary key. |

Only use fields supported by the selected generator. Reject unknown fields, duplicate YAML keys and incompatible values. Required fields still apply when the null percentage is 100. The column names below are examples. Choose one rule block for each column you want to describe.

## How to count and validate values

- Percentages range from 0 to 100. Calculate each category’s share of the row count, round down, then give leftover rows to the largest fractional remainders. Resolve ties in the order listed. Shuffle the assigned row positions. The order is null, then non-null. For 100 rows and 5% nulls, generate 5 missing and 95 populated values.
- Omit `null_percentage` on every partition or clustering key. Reject nulls in key values.
- Use `generator: uuid` for a single UUID primary key. Reject a fixed UUID as the entire key for a request of more than one row. A fixed UUID can be one component of a larger key when the other components make each full key distinct.
- A generated UUIDv4 has a very low collision probability. The future insertion engine must still check full keys within a run. No separate uniqueness flag is needed.

## Copyable YAML

```yaml
columns:
  id:
    generator: uuid
  reference_id:
    generator: uuid
    null_percentage: 5
  source_id:
    generator: fixed
    fixed_value: "9db3bb15-c789-49db-ac50-f12f4b525f31"
```

## Possible outputs

| Example column | Possible values |
|---|---|
| `id` | `488ca9bb-db06-49d8-95a1-e568c7290282` |
| `reference_id` | A fresh UUIDv4 or null |
| `source_id` | `9db3bb15-c789-49db-ac50-f12f4b525f31` on each row |

## Mistake to avoid

A UUID field does not accept a sequential label such as `siva_001`. Use the text category for that format.
