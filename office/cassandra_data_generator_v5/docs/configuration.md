# Configuration

The CLI reads the file named by `--config`, then the `CASSANDRA_CONFIG` environment variable if no option is supplied. The default is config.yaml next to main.py. Rule files and report directories resolve relative to the main YAML.

For a small trial, copy config.yaml to small.yaml in the same directory. Keep the other settings and replace only the data_insertion section.

```yaml
data_insertion:
  batch_size: 3
  concurrency: 2
  write_timeout: 15
  tables:
    - table_name: test_01.table_d
      config_file: table_configs/table_d.yaml
      record_count: 3
```

Check the schema with `python main.py --config small.yaml --preflight`. Run `python main.py --config small.yaml` to attempt three writes.

- batch_size limits rows held for the current write cycle. concurrency limits worker threads. write_timeout is in seconds.
- Each table name is an exact keyspace and table pair. Entries run in the configured order.
- The five top-level table files supply rules for every column. For the six child tables, omit inherited columns from the child rule files.
- For each child entry, map every parent primary key column to a distinct, type-compatible column. The per-parent minimum and maximum are inclusive.
- Other column values are generated independently. For example, total_value is sampled independently of quantity and unit_price.

See [column rules](data_generation_rules/README.md), [parent and child examples](data_generation_rules/guides/parent_child_relationships.md) and [log settings](observability.md).
