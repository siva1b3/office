"""Generate batches lazily while retaining only full primary keys and quotas."""

from random import Random

from core.exceptions import KeyExhaustedError


class DataGenerator:
    def __init__(self, columns, keys, rng=None):
        self.columns = columns
        self.keys = keys
        self.rng = rng or Random()
        self._seen = set()

    def _key(self, row):
        return tuple(row[k] for k in self.keys)

    def generate_record(self, inherited=None):
        # Pick one quota slot per column. Retries keep the original categories
        # and do not advance sequences or consume another row's quota.
        sources = {name: col.take(self.rng) for name, col in self.columns.items()}
        row = {name: src.draw(self.rng) for name, src in sources.items()}
        if inherited:
            if row.keys() & inherited.keys():
                raise ValueError("Inherited columns cannot be generated")
            row.update(inherited)
        for _ in range(100):
            key = self._key(row)
            if key not in self._seen:
                self._seen.add(key)
                return row
            for name in self.keys:
                if name in sources and sources[name].variable:
                    row[name] = sources[name].draw(self.rng)
        raise KeyExhaustedError(
            "Cannot generate another distinct full primary key. Widen key ranges."
        )

    def generate_batches(self, batch_size, groups=None):
        """A normal table is one group with no inherited values."""
        if type(batch_size) is not int or batch_size < 1:
            raise ValueError("batch_size must be a positive integer")
        if groups is None:
            groups = [({}, next(iter(self.columns.values())).remaining)]
        batch = []
        for inherited, count in groups:
            for _ in range(count):
                batch.append(self.generate_record(inherited))
                if len(batch) == batch_size:
                    yield batch
                    batch = []
        if batch:
            yield batch
