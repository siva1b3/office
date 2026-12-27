from .exceptions import MappingError


class ColumnMapper:
    def __init__(self, mapping):
        if not mapping or len(set(mapping.values())) != len(mapping):
            raise MappingError("Expected distinct destination columns")
        self.mapping = mapping

    def map(self, parent):
        if parent.keys() != self.mapping.keys():
            raise MappingError("Mapping must include every parent key")
        return {target: parent[source] for source, target in self.mapping.items()}
