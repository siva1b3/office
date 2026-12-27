# Geographic coordinates in Cassandra text columns

Use `generator: geographic` to store a latitude, a longitude or one latitude–longitude pair as a string. Each axis is sampled independently. A point may be in water or outside a named region. These rules do not model routes, distances or real addresses.

## Choose a representation

These examples show the same point at latitude 16.5062 and longitude −80.648.

| Format | Meaning | Output with default precision and hemisphere letters |
|---|---|---|
| DD | Decimal degrees | `16.506200° N, 80.648000° W` |
| DDM | Degrees and decimal minutes | `16° 30.372′ N, 80° 38.880′ W` |
| DMS | Degrees, minutes and decimal seconds | `16° 30′ 22.32″ N, 80° 38′ 52.80″ W` |

## Column settings

| Field | Default | Allowed values and behavior |
|---|---|---|
| `generator` | Required | `geographic` on a Cassandra `text` column |
| `coordinate_type` | Required | `latitude`, `longitude` or `lat_long` in that order for a pair |
| `format` | `DD` | `DD`, `DDM` or `DMS` |
| `min_latitude`, `max_latitude` | −90, 90 | Inclusive signed degrees for latitude or a pair |
| `min_longitude`, `max_longitude` | −180, 180 | Inclusive signed degrees for longitude or a pair |
| `decimal_places` | DD 6, DDM 3, DMS 2 | Integer from 0 to 9 for the final component only |
| `direction` | `hemisphere` | `signed` uses a minus sign for south or west. `hemisphere` appends N, S, E or W. A single axis also accepts a specific letter as a filter. |
| `include_symbols` | `true` | Set to `false` to omit degree, minute and second marks. Spaces between components remain. |
| `separator` | `", "` | Nonempty string between latitude and longitude. Only valid for `lat_long`. |
| `null_percentage` | 0 | Fraction of rows in percent with a missing value |
| `empty_percentage` | 0 | Fraction of rows in percent with the empty string |

## Copyable examples

Use the actual column names from your table. Keep only the blocks you need.

```yaml
columns:
  latitude_dd:
    generator: geographic
    coordinate_type: latitude
    format: DD
    direction: signed
    include_symbols: false
    min_latitude: -20
    max_latitude: 20
    decimal_places: 6
    null_percentage: 10
    empty_percentage: 5

  longitude_ddm:
    generator: geographic
    coordinate_type: longitude
    format: DDM
    direction: W
    min_longitude: -120
    max_longitude: -70
    decimal_places: 3

  pair_dms:
    generator: geographic
    coordinate_type: lat_long
    format: DMS
    direction: hemisphere
    min_latitude: 16
    max_latitude: 17
    min_longitude: 80
    max_longitude: 81
    decimal_places: 2
    include_symbols: true
    separator: ", "

  pair_signed_dd:
    generator: geographic
    coordinate_type: lat_long
    format: DD
    direction: signed
    include_symbols: false
    separator: "|"
```

The four rules can produce `-12.345678`, `80° 38.880′ W`, `16° 30′ 22.32″ N, 80° 38′ 52.80″ E` and `16.506200|-80.648000`, respectively. See the [YAML examples](../examples/geographic_coordinates.yaml) for the same blocks.

## Validation and sampling

- Supply numeric bounds in signed decimal degrees, including for DDM and DMS. Use negative bounds for south and west. For example, west longitudes between 70° and 120° use −120 to −70. The minimum cannot exceed the maximum. Intervals cannot wrap across the date line.
- For a single axis, N or E restricts values to zero and above. S or W restricts values to strictly negative coordinates. Zero renders as N or E in hemisphere mode. For a pair, set signed latitude and longitude bounds separately to restrict the hemispheres.
- Sampling is uniform over representable ticks on each axis. Bounds are rounded inward. Minutes and seconds stay below 60. If no tick fits, validation fails. For example, DD with zero decimal places cannot represent any latitude from 0.1 to 0.2. Increase precision or widen the bounds.
- Both percentages must be in 0–100 and their sum cannot exceed 100. They are mutually exclusive. Counts use largest-remainder rounding across the entire table, with ties resolved in the order null, empty, populated. For 1,000 rows, 10% null and 5% empty yield 100 missing, 50 empty and 850 populated values. A pair occupies one string and one quota slot. Separate columns have independent quotas.
- Omit both percentage fields on all primary key columns, even at zero. A narrow range or low precision can reduce key capacity. The sample tables use UUID primary keys.
