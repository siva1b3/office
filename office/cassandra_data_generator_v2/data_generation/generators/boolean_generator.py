from . import ColumnGenerator, allocate, constant, fields


class BooleanGenerator(ColumnGenerator):
    def random(self, args, nulls):
        fields(args, optional=["true_percentage"])
        missing, populated = allocate(self.size, nulls)
        yes, no = allocate(populated, args.get("true_percentage", 50))
        self.add(missing, constant(None))
        self.add(yes, constant(True))
        self.add(no, constant(False))

    def literal(self, method, args, size):
        if method != "fixed" or type(args.get("fixed_value")) is not bool:
            raise ValueError("expected random or fixed with true/false")
        fields(args, ["fixed_value"])
        return constant(args["fixed_value"])
