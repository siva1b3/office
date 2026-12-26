# Text

**Applies to** `text`  
**Example file** `examples/text.yaml`

Choose random characters, a list of allowed labels, a numbered pattern or a constant. An empty string has length zero. A null means the value is missing.

## Choose a generator

| Generator | Behavior |
|---|---|
| `random` | Pick a length uniformly, then pick each character uniformly from the selected set. |
| `choice` | Pick one item from the list for each populated row. |
| `sequence` | Render the next number inside a text pattern. |
| `fixed` | Reuse the supplied value for all populated rows. |

## Parameters

| Parameter | Used by | Default or requirement | Meaning |
|---|---|---|---|
| `generator` | All | `random` | Select a method from the generator table. |
| `min_length` | random | Required | Smallest generated length in characters. Positive integer. |
| `max_length` | random | Required | Largest generated length in characters, at least min_length. |
| `character_set` | random | alphanumeric | Select one of the four character sets listed below. |
| `empty_percentage` | All | 0 | Share of all rows containing the empty string. Omit for primary keys. |
| `values` | choice | Required | Nonempty list of distinct nonempty strings. Choose uniformly with replacement. No null entries. |
| `fixed_value` | fixed | Required | One valid value of this type for every non-null row. |
| `pattern` | sequence | Required | Text containing one integer placeholder, such as siva_{:03d}. |
| `start` | sequence | 1 | First integer in the sequence. |
| `step` | sequence | 1 | Nonzero integer increment. Negative steps count down. |
| `null_percentage` | All | 0 | Percentage of all rows that receive a missing value. Omit this field on a primary key. |

Only use fields supported by the selected generator. Reject unknown fields, duplicate YAML keys and incompatible values. Required fields still apply when the null percentage is 100. The column names below are examples. Choose one rule block for each column you want to describe.

## How to count and validate values

- Percentages range from 0 to 100. Calculate each category’s share of the row count, round down, then give leftover rows to the largest fractional remainders. Resolve ties in the order listed. Shuffle the assigned row positions. The order is null, empty, then populated. The first two percentages together cannot exceed 100. For 1,000 rows with 10% nulls and 5% empty strings, 850 contain populated text.
- Omit both percentage fields on primary keys. The V1 policy excludes empty key strings as well as missing keys.
- `alphabetic` uses A–Z and a–z. `numeric` uses 0–9. `alphanumeric` combines letters and digits. `alphanumeric_special` adds `!@#$%_-.` to letters and digits.
- Use exactly one placeholder, either `{}` or a zero-padded integer like `{:03d}`. The width is a minimum. After `siva_999` comes `siva_1000`. Missing and empty positions do not consume a number.
- Quote text that looks numeric or boolean to preserve it as a string. Use nonempty strings in lists and fixed values. Length limits apply only to generated random strings.

## Copyable YAML

```yaml
columns:
  reference:
    generator: random
    min_length: 6
    max_length: 10
    character_set: alphanumeric
    null_percentage: 10
    empty_percentage: 5
  department:
    generator: choice
    values: ["Engineering", "Finance", "Operations"]
  name:
    generator: sequence
    pattern: "siva_{:03d}"
    start: 1
    step: 1
  country:
    generator: fixed
    fixed_value: "India"
```

## Possible outputs

| Example column | Possible values |
|---|---|
| `reference` | `Q8nM2a`, `""` or null |
| `department` | Engineering, Finance or Operations |
| `name` | `siva_001`, `siva_002`, `siva_003`, … |
| `country` | India |

## Mistake to avoid

For a numbered name, choose `sequence`. A pattern on the `random` generator is invalid. For a fixed-length random code, set both length fields to the same positive number.
