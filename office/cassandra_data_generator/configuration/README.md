# Configuration

Use `ConfigManager` to read one main YAML file and resolve its table files. This package requires PyYAML. Run the example from the project root.

```python
from configuration import ConfigManager

config = ConfigManager("config.yaml")
for job in config.load_jobs():
    print(job.qualified_name, job.count, len(job.children))
```

## How the files work together

| File | Responsibility |
|---|---|
| [config_manager.py](config_manager.py) | Select the path and expose the parsed settings through `data`. |
| [yaml_loader.py](yaml_loader.py) | Load mappings safely and reject duplicate YAML keys. |
| [table_config_loader.py](table_config_loader.py) | Resolve relative paths and check target names, counts and mappings. |
| [models.py](models.py) | Store each TableJob and its optional Relationship. |
| [exceptions.py](exceptions.py) | Define ConfigurationError for invalid input. |

A top-level job's count is the requested number of records. A child job's count is an upper bound. Its actual count depends on confirmed parent inserts. The loader preserves partial column rules. Live validation determines which keys are required.

For a new option, update the relevant loader and its accepted fields. To change output values, edit the [table rules](../table_configs/README.md) instead. Test with `python -m unittest discover -s tests -p test_configuration.py`.
