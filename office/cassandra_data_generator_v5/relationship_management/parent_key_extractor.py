class ParentKeyExtractor:
    @staticmethod
    def extract(rows, indices, keys):
        return [{name: rows[i][name] for name in keys} for i in indices]
