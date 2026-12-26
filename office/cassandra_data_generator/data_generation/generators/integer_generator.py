from . import NumericGenerator, fields, integer, sequence


class IntegerGenerator(NumericGenerator):
    def encode(self, value):
        bits = {"smallint": 16, "int": 32, "bigint": 64}[self.cql_type]
        bound = 1 << (bits - 1)
        if not -bound <= integer(value) < bound:
            raise ValueError(f"value exceeds {self.cql_type} range")
        return value

    @staticmethod
    def decode(value):
        return value

    def literal(self, method, args, size):
        if method == "sequence":
            fields(args, optional=["start", "step"])
            return sequence(args, size, self.encode)
        return super().literal(method, args, size)
