# Table configuration files

Each YAML file contains one `columns` mapping. The main [config.yaml](../config.yaml) selects which files to load. This folder has five top-level files and six child files.

| File family | Required keys in top-level YAML | Inherited fields in child tables |
|---|---|---|
| table_a | id | employee_id or parent_employee_id |
| table_b | region_id, category, measurement | The three mapped regional key values |
| table_c | device_id, location, recorded_at | The three mapped telemetry key values |
| table_d | id | No children |
| table_e | id | No children |

Each supplied child table also needs a generated child_id. Omit the mapped keys from its YAML.

## Skip experience

In [table_a.yaml](table_a.yaml), remove the entire experience block including its nested settings. Keep the rest of the file unchanged. A minimal valid version is also possible.

```yaml
columns:
  id: {generator: uuid}
  name: {generator: sequence, pattern: "employee_{:03d}"}
```

The command warns once with all omitted columns and inserts only id and name. A bare `experience:` is an invalid rule. To deliberately generate nulls for some rows, configure a valid rule with null_percentage.

Run `python main.py --preflight` from the project root to check the rules against the live schema. [Column examples](../docs/data_generation_rules/examples/README.md) cover the supported types.
