# Data generation

`DataGenerator` converts column types and rules into batches of Python dictionaries. It uses the standard library and needs no database connection.

```python
from data_generation import DataGenerator

generator = DataGenerator(
    types={"id": "int", "name": "text"},
    rules={"id": {"generator": "sequence"},
           "name": {"generator": "sequence", "pattern": "user_{:03d}"}},
    keys=("id",),
    count=3,
)
batches = list(generator.generate_batches(batch_size=2))
assert [len(batch) for batch in batches] == [2, 1]
```

| File | Responsibility |
|---|---|
| [data_generator.py](data_generator.py) | Compile supplied rules, estimate key capacity and resize child quotas for the actual count. |
| [generator_registry.py](generator_registry.py) | Select the generator for a type or geographic rule. |
| [batch_generator.py](batch_generator.py) | Draw values, merge inherited keys and yield batches. |
| [quota_allocator.py](quota_allocator.py) | Validate shared rule fields, allocate counts and construct value sources. |
| [primary_key_manager.py](primary_key_manager.py) | Track full key tuples and retry variable key fields. |
| [exceptions.py](exceptions.py) | Define KeyExhaustedError when key retries run out. |

Only supplied rules produce values. Child groups supply inherited keys. An omitted regular column is absent from the row. A configured null quota can produce a field whose value is None.

Duplicate checks retain full keys for one table. If generation exhausts its retry budget, widen the key space or reduce the count. To add a type, follow the [generator guide](generators/README.md).
