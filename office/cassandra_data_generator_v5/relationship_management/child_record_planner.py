from .models import ChildPlan


class ChildRecordPlanner:
    def __init__(self, rng):
        self.rng = rng

    def plan(self, parents, mapper, minimum, maximum):
        if type(minimum) is not int or type(maximum) is not int or not 0 <= minimum <= maximum:
            raise ValueError("Expected 0 <= minimum <= maximum")
        groups = []
        for parent in parents:
            values = mapper.map(parent)
            count = self.rng.randint(minimum, maximum)
            if count:
                groups.append((values, count))
        return ChildPlan(groups, sum(n for _, n in groups))
