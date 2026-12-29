"""Exact bounded planner for the existing two-observation DSL search.

Candidate-only predictions are cached; never cache the user's observations.
The lower bound for a partition of n hypotheses is (1, n) in the legacy
(max group size, sum of squared sizes) objective. Ties use original menu
indices. Thus pruning cannot change the legacy policy.
"""
from .sequential_probe import output


class CachedPlan:
    def __init__(self, programs, queries, *, bound=False, incremental=False):
        self.programs, self.queries = programs, queries
        self.bound = bound
        self.incremental = incremental
        self.cache = {}
        self.executions = 0

    def value(self, j, i):
        key = (j, i)
        if key not in self.cache:
            self.cache[key] = output(self.programs[i], self.queries[j])
            self.executions += 1
        return self.cache[key]

    def partition(self, j, live):
        groups = {}
        for i in live:
            groups.setdefault(self.value(j, i), []).append(i)
        return list(groups.values())

    def second(self, first, live):
        # The optimum for any singleton is known without predicting its value.
        if len(live) == 1:
            return (0 if first else 1), (1, 1)
        best = None
        for j in range(len(self.queries)):
            if j == first:
                continue
            if self.incremental and best is not None:
                counts = {}
                worst = squared = 0
                remaining = len(live)
                for i in live:
                    value = self.value(j, i)
                    n = counts.get(value, 0) + 1
                    counts[value] = n
                    worst = max(worst, n)
                    squared += 2*n - 1
                    remaining -= 1
                    # Each unobserved hypothetical output contributes at
                    # least one to the final squared partition mass.
                    if (worst, squared + remaining, j) >= best:
                        break
                else:
                    score = (worst, squared, j)
                    if best is None or score < best:
                        best = score
                    if score[:2] == (1, len(live)):
                        break
                continue
            sizes = list(map(len, self.partition(j, live)))
            score = (max(sizes), sum(n*n for n in sizes), j)
            if best is None or score < best:
                best = score
            if score[:2] == (1, len(live)):
                break
        return best[2], best[:2]

    def first(self):
        best = None
        for j in range(len(self.queries)):
            groups = self.partition(j, range(len(self.programs)))
            # Worst final group and squared-size sum. Unvisited groups have
            # squared-size sum at least their cardinality.
            worst, squared = 1, 0
            remaining = len(self.programs)
            for group in groups:
                _, score = self.second(j, group)
                worst = max(worst, score[0])
                squared += score[1]
                remaining -= len(group)
                if self.bound and best is not None and (
                    worst, squared + remaining, j
                ) >= best:
                    break
            else:
                score = (worst, squared, j)
                if best is None or score < best:
                    best = score
                if score[:2] == (1, len(self.programs)):
                    break
        return best[2]
