"""Sequential linear bandit for bounded tile search. Lower log latency wins."""
import math
import numpy as np


class TilePolicy:
    """A feature is the fraction of positions served by a particular tile.

    Refit in closed form after each trial. A past observation is a weak prior,
    never a substitute for actually measuring a candidate in this session.
    """
    def __init__(self, length, maximum):
        if (type(length) is not int or not 1 <= length <= 256 or
                type(maximum) is not int or not 1 <= maximum <= 16):
            raise ValueError("invalid shape")
        self.length = length
        self.maximum = maximum
        self.precision = np.eye(maximum)*.2
        self.rhs = np.zeros(maximum)
        self.seen = set()

    def vector(self, plan):
        if (not isinstance(plan, tuple) or not 1 <= len(plan) <= self.length or
                any(type(b) is not int or not 1 <= b <= self.maximum for b in plan)
                or sum(plan) != self.length):
            raise ValueError("invalid plan")
        return np.bincount(plan, weights=plan, minlength=self.maximum+1)[1:]/self.length

    def observe(self, plan, relative_time, *, prior=False):
        x = self.vector(plan)
        if (type(relative_time) not in (int, float) or not math.isfinite(relative_time)
                or relative_time <= 0 or type(prior) is not bool):
            raise ValueError("invalid timing")
        weight = .25 if prior else 1.
        self.precision += weight*np.outer(x, x)
        self.rhs += weight*x*np.clip(math.log(relative_time), -3., 3.)
        if not prior:
            self.seen.add(plan)

    def prices(self):
        """Additive integer surrogate for a discrete search engine."""
        rates = np.exp(np.clip(np.linalg.solve(self.precision, self.rhs), -3., 3.))
        return [round(1_000_000*i*float(v)) for i, v in enumerate(rates, 1)]

    def propose(self, plans):
        inverse = np.linalg.inv(self.precision)
        theta = inverse @ self.rhs
        # Aim for at least three additional dominant tile sizes. An early
        # low latency can otherwise monopolize every acquisition.
        def dominant(plan):
            return int(np.argmax(self.vector(plan)))+1
        explored = {dominant(p) for p in self.seen}
        def score(plan):
            x = self.vector(plan)
            bonus = .16*math.sqrt(max(0., float(x @ inverse @ x)))
            reuse = len(explored) < 5 and dominant(plan) in explored
            return reuse, float(x @ theta)-bonus, len(plan), plan
        return min((p for p in plans if p not in self.seen), key=score, default=None)
