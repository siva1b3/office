# YAML examples

The ten type-specific YAML files contain sample column rules. Choose a file using the [catalog](../README.md), copy a single column block into a [table file](../../../table_configs/README.md) and rename it to match an existing column. Keep the required primary key rules.

Example for an optional integer column in table_a.yaml

```yaml
columns:
  id: {generator: uuid}
  experience: {generator: random, min: 1, max: 35}
```

If the range is unknown, remove the experience block. Its value will be unset for newly inserted rows.

[parent_child_relationships.yaml](parent_child_relationships.yaml) is a separate example of the data_insertion section. Its paths are relative to this directory. Update them when moving the example to the main configuration.
