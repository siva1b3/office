from .exceptions import KeyExhaustedError


class PrimaryKeyManager:
    def __init__(self, keys):
        self.keys = tuple(keys)
        self._seen = set()

    def ensure_unique(self, row, sources, rng):
        # Redraw only variable key fields. Keep quotas and sequences unchanged.
        for _ in range(100):
            key = tuple(row[name] for name in self.keys)
            if key not in self._seen:
                self._seen.add(key)
                return
            for name in self.keys:
                if name in sources and sources[name].variable:
                    row[name] = sources[name].draw(rng)
        raise KeyExhaustedError("Cannot generate another distinct primary key. Widen key ranges.")
