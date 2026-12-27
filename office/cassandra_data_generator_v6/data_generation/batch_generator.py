from .primary_key_manager import PrimaryKeyManager


class BatchGenerator:
    def __init__(self, columns, keys, rng):
        self.columns = columns
        self.keys = PrimaryKeyManager(keys)
        self.rng = rng

    def _record(self, inherited):
        sources = {name: column.take(self.rng) for name, column in self.columns.items()}
        row = {name: source.draw(self.rng) for name, source in sources.items()}
        row.update(inherited)
        self.keys.ensure_unique(row, sources, self.rng)
        return row

    def batches(self, size, groups):
        if type(size) is not int or size < 1:
            raise ValueError("Batch size must be a positive integer")
        batch = []
        for inherited, count in groups:
            if inherited.keys() & self.columns.keys():
                raise ValueError("Inherited columns cannot be generated")
            for _ in range(count):
                batch.append(self._record(inherited))
                if len(batch) == size:
                    yield batch
                    batch = []
        if batch:
            yield batch
