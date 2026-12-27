from .exceptions import StatementError


class StatementBuilder:
    @staticmethod
    def _quote(name):
        if not isinstance(name, str) or not name or "\x00" in name:
            raise StatementError("Invalid identifier")
        return '"' + name.replace('"', '""') + '"'

    def insert(self, keyspace, table, columns):
        if not columns or len(columns) != len(set(columns)):
            raise StatementError("Expected distinct column names")
        target = f"{self._quote(keyspace)}.{self._quote(table)}"
        names = ", ".join(map(self._quote, columns))
        placeholders = ", ".join("?" for _ in columns)
        return f"INSERT INTO {target} ({names}) VALUES ({placeholders}) IF NOT EXISTS"
