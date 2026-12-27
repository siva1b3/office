# Relationship management

`RelationshipManager` extracts confirmed parent keys and plans child groups. It uses only the standard library. Each group is a pair containing inherited values and the number of child rows to generate.

```python
from relationship_management import RelationshipManager

manager = RelationshipManager()
rows = [{"id": 10}, {"id": 11}]
parents = manager.confirmed_keys(rows, [1], ("id",))
plan = manager.plan(parents, {"id": "employee_id"}, 2, 2)
assert plan.groups == [({"employee_id": 11}, 2)]
assert plan.count == 2
```

Only the second input was confirmed. Both children inherit its key.

- [relationship_manager.py](relationship_manager.py) exposes confirmed_keys and plan.
- [parent_key_extractor.py](parent_key_extractor.py) selects the primary key fields by confirmed batch index.
- [column_mapper.py](column_mapper.py) maps parent names to child names and checks completeness.
- [child_record_planner.py](child_record_planner.py) samples the configured inclusive range for each parent and skips zero-count groups.
- [models.py](models.py) holds the groups and total in ChildPlan.
- [exceptions.py](exceptions.py) defines MappingError for mismatched keys.

To add a child, edit the [main configuration](../config.yaml) and its table file. Include every parent partition and clustering column in the mapping. The child rule file supplies only independent fields. See the [composite examples](../docs/data_generation_rules/guides/parent_child_relationships.md).
