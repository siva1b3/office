from ..quota_allocator import QuotaAllocator, RuleValidator, Source
from .base_generator import ColumnGenerator


class BooleanGenerator(ColumnGenerator):
    def random(self, args, nulls):
        RuleValidator.fields(args, optional=["true_percentage"])
        missing, populated = QuotaAllocator.allocate(self.size, nulls)
        yes, no = QuotaAllocator.allocate(populated, args.get("true_percentage", 50))
        self.add(missing, Source.constant(None))
        self.add(yes, Source.constant(True))
        self.add(no, Source.constant(False))

    def literal(self, method, args, size):
        if method != "fixed" or type(args.get("fixed_value")) is not bool:
            raise ValueError("expected random or fixed with true/false")
        RuleValidator.fields(args, ["fixed_value"])
        return Source.constant(args["fixed_value"])
