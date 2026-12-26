"""Generate batches lazily while retaining only full primary keys and quotas."""

from random import Random


class DataGenerator:
    def __init__(self, columns, keys, rng=None):
        self.columns = columns
        self.keys = keys
        self.rng = rng or Random()
        self._seen = set()

    def _key(self, row):
        return tuple(row[k] for k in self.keys)

    def generate_record(self):
        # Pick one quota slot per column. Retries keep the original categories
        # and do not advance sequences or consume another row's quota.
        sources = {name: col.take(self.rng) for name, col in self.columns.items()}
        row = {name: src.draw(self.rng) for name, src in sources.items()}
        for _ in range(100):
            key = self._key(row)
            if key not in self._seen:
                self._seen.add(key)
                return row
            for name in self.keys:
                if sources[name].variable:
                    row[name] = sources[name].draw(self.rng)
        raise ValueError("Cannot generate another distinct full primary key. Widen key ranges.")

    def generate_batches(self, batch_size):
        if type(batch_size) is not int or batch_size < 1:
            raise ValueError("batch_size must be a positive integer")
        remaining = next(iter(self.columns.values())).remaining
        while remaining:
            amount = min(batch_size, remaining)
            yield [self.generate_record() for _ in range(amount)]
            remaining -= amount
