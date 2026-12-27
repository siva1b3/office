from ..quota_allocator import QuotaAllocator, RuleValidator, Source


class ColumnGenerator:
    default = "random"
    extra_fields = ()

    def __init__(self, cql_type, rule, size):
        self.cql_type = cql_type
        self.size = size
        self.pools = []
        self.remaining = size
        args = rule.copy()
        method = args.pop("generator", self.default)
        nulls = args.pop("null_percentage", 0)
        if method == "random" and self.default == "random":
            self.random(args, nulls)
        else:
            populated = self._split(nulls)
            self.add(populated, self.literal(method, args, populated))

    def _split(self, nulls):
        missing, populated = QuotaAllocator.allocate(self.size, nulls)
        self.add(missing, Source.constant(None))
        return populated

    def add(self, amount, source):
        if amount:
            self.pools.append([amount, source])

    def take(self, rng):
        """Sample without replacement from remaining quotas, in constant space."""
        ticket = rng.randrange(self.remaining) if len(self.pools) > 1 else 0
        for pool in self.pools:
            if ticket < pool[0]:
                pool[0] -= 1
                self.remaining -= 1
                return pool[1]
            ticket -= pool[0]
        raise RuntimeError("Quota exhausted")

    def literal(self, method, args, size):
        if method == "fixed":
            RuleValidator.fields(args, ["fixed_value"], self.extra_fields)
            return Source.constant(self.parse(args["fixed_value"], args))
        if method == "choice":
            RuleValidator.fields(args, ["values"], self.extra_fields)
            values = args["values"]
            if not isinstance(values, list) or not values:
                raise ValueError("values must be a nonempty list")
            items = [self.parse(v, args) for v in values]
            if len(set(items)) != len(items):
                raise ValueError("choices must be distinct after conversion")
            return Source(lambda rng: rng.choice(items), len(items) > 1, len(items))
        raise ValueError(f"unsupported generator {method!r}")

    def parse(self, value, args):
        raise NotImplementedError

    def random(self, args, nulls):
        raise NotImplementedError


class TemporalGenerator(ColumnGenerator):
    def random(self, args, nulls):
        RuleValidator.fields(args, ["min", "max"])
        low, high = (self.parse(args[k], args) for k in ("min", "max"))
        if low > high:
            raise ValueError("min cannot exceed max")
        span, draw = self.build_range(low, high)
        missing, populated = QuotaAllocator.allocate(self.size, nulls)
        self.add(missing, Source.constant(None))
        self.add(populated, Source(draw, span > 0, span + 1))


class NumericGenerator(ColumnGenerator):
    def parse(self, value, args):
        return self.decode(self.encode(value))

    def random(self, args, nulls):
        RuleValidator.fields(
            args, ["min", "max"], ["zero_percentage", "outliers", *self.extra_fields]
        )
        low, high = (self.encode(args[k]) for k in ("min", "max"))
        if low > high:
            raise ValueError("min cannot exceed max")
        out = args.get("outliers", {})
        if "outliers" in args:
            RuleValidator.fields(out, ["min", "max", "percentage"])
            outer_low, outer_high = self.encode(out["min"]), self.encode(out["max"])
            if outer_low > low or outer_high < high:
                raise ValueError("outlier bounds must enclose normal bounds")
        missing, zeros, unusual, normal = QuotaAllocator.allocate(
            self.size, nulls, args.get("zero_percentage", 0), out.get("percentage", 0)
        )
        self.add(missing, Source.constant(None))
        self.add(zeros, Source.constant(self.decode(0)))
        reserve = "zero_percentage" in args
        if unusual:
            ranges = [(outer_low, low - 1), (high + 1, outer_high)]
            self.add(unusual, Source.interval_source(ranges, reserve, self.decode))
        if normal:
            self.add(normal, Source.interval_source([(low, high)], reserve, self.decode))
