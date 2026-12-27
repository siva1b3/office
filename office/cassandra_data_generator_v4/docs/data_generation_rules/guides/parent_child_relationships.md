# Parent and child tables

A parent can contribute zero or more rows to each child table. The main YAML controls the relationship. Each child YAML describes only the columns the generator must produce.

## Start with a small run

The [small example](../examples/parent_child_relationships.yaml) selects three employees, zero to three skill rows per employee and exactly two training rows per employee. With all writes successful, the run creates 9–18 rows in total.

To try it, replace only the `data_insertion` block in the project root configuration with the following block. Keep the connection, logging, health and schema sections.

```yaml
data_insertion:
  batch_size: 10
  concurrency: 2
  write_timeout: 15
  tables:
    - table_name: test_01.table_a
      config_file: table_configs/table_a.yaml
      record_count: 3
      children:
        - table_name: test_01.table_a_child_01
          config_file: table_configs/table_a_child_01.yaml
          records_per_parent: {min: 0, max: 3}
          column_mapping:
            id: employee_id
        - table_name: test_01.table_a_child_02
          config_file: table_configs/table_a_child_02.yaml
          records_per_parent: {min: 2, max: 2}
          column_mapping:
            id: parent_employee_id
```

For one confirmed employee with ID `a28a7e54-86be-4d7f-b82d-dde9f763deae`, the first draw might give zero skills. Both training rows will carry that same ID in `parent_employee_id`. Each row receives its own `child_id` UUID.

## Configure a relationship

| Setting | Meaning |
|---|---|
| `children` | Optional list on a top-level table. One level is supported. |
| `table_name` | Unique `keyspace.table` target. Child keyspaces may differ from the parent. |
| `config_file` | Path to a column rules file, relative to the main YAML. |
| `records_per_parent.min` | Smallest allowed number of children. Must be a nonnegative integer. |
| `records_per_parent.max` | Largest allowed number, inclusive and at least the minimum. |
| `column_mapping` | Parent key name on the left, child column name on the right. Include every partition and clustering key exactly once. |

Only top-level tables use `record_count`. The shipped ranges are 0–100. Each confirmed parent receives a separate uniform draw for each child table. Equal bounds give a fixed count. Zero for both bounds generates no rows. Omit a child entry to skip its schema check as well.

### Composite keys

For `table_b`, map the full three-column key even though only `region_id` is the partition key.

```yaml
column_mapping:
  region_id: parent_region_id
  category: product_category
  measurement: original_measurement
```

For `table_c`, both partition columns and the timestamp clustering column must be mapped.

```yaml
column_mapping:
  device_id: sensor_id
  location: sensor_location
  recorded_at: reading_at
```

The example child schemas group each parent's rows in one Cassandra partition. A UUID clustering column distinguishes siblings. The application copies the typed key values directly, including the normalized float and timestamp. Each target column must exist and match its source type. Do not add a generation rule for a mapped column.

## Shared execution path

1. The loader reads all root and child YAML files. The validator compares every target against Cassandra metadata before any inserts. For children, it checks the maximum possible row count, so a sequence must support the largest configured run.
2. The normal generator produces the parent batches. The inserter uses individual conditional writes and reports the indices of confirmed rows.
3. Only the confirmed primary keys from the current run are retained for that parent. The relationship manager draws counts and maps each contributing key once per child table.
4. The common generator uses those groups as inputs. Normal column quotas and sequences span the planned total for that child table. A batch can cross parent boundaries. There is one prepared statement per nonempty table.
5. Both children finish before the next top-level table starts. Existing parent rows are never scanned. No Cassandra foreign key is installed.

## What happens if a write fails?

| Outcome | Behavior |
|---|---|
| Parent conflict or unconfirmed write | Skip the parent for every child table. Keep processing other rows. |
| Child conflict or unconfirmed write | Count it and continue with the remaining children. |
| Zero drawn | No child rows requested for that parent and relationship. This is a valid outcome. |
| Invalid mapping or missing table | Preflight stops the run before writes. |
| Failed health check, statement preparation or generation error | Stop the run. Earlier successful writes remain. |

A timeout leaves the server outcome uncertain. There is no application retry, backfill, rollback or automatic reconciliation. The requested range applies to generated rows. Failed writes can reduce the stored count. External changes can also delete a parent after it was inserted.

Review `parents_skipped_for_children`, `children_planned`, `batch_finished`, `table_finished` and `run_finished`. A completed run with row errors reports `partial=true`. The process may exit successfully in that case.

## Verify a relationship

Select one employee from the current run in an isolated test keyspace. Replace the example UUID in both queries with the selected ID.

```sql
SELECT id FROM test_01.table_a LIMIT 5;
SELECT * FROM test_01.table_a_child_01 WHERE employee_id = a28a7e54-86be-4d7f-b82d-dde9f763deae;
SELECT * FROM test_01.table_a_child_02 WHERE parent_employee_id = a28a7e54-86be-4d7f-b82d-dde9f763deae;
```
