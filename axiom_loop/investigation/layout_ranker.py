"""Transfer a small latency regressor between vector modes or machines.

Source timings inform a shortlist. Target measurements still decide the
winner. Host identity is a group label and never enters the feature vector.
"""
import math
import numpy as np


def features(shape, option):
    width, length, bits = shape
    storage, full, fuse = option
    if (any(type(x) is not int for x in (*shape, *option)) or
            not 1 <= width <= 2048 or not 1 <= length <= 4096 or bits not in (256, 512)
            or storage not in (1, 2, 4) or full not in (0, 1) or fuse not in (0, 1)):
        raise ValueError("invalid shape or option")
    return [math.log2(width/128), math.log2(length/24), bits/256-1,
            float(storage == 1), float(storage == 2), float(storage == 4),
            float(full), float(fuse), math.log2(storage*width*width/65536),
            float(length%6)/6]


class LayoutRanker:
    """One tanh hidden layer, supervised on within-shape centered log time."""
    def __init__(self, source, target, *, seed=730):
        if not source or not target or any(r["device"] == target for r in source):
            raise ValueError("a disjoint source device is required")
        self.target = target
        x, y = [], []
        for record in source:
            times = record["times"]
            if (not 2 <= len(times) <= 64 or
                    len({tuple(pair[0]) for pair in times}) != len(times) or
                    any(type(t) not in (int, float) or not math.isfinite(t) or t <= 0
                        for _, t in times)):
                raise ValueError("invalid training measurements")
            logs = np.log([t for _, t in times])
            x.extend(features(record["shape"], opt) for opt, _ in times)
            y.extend(logs-logs.mean())
        x, y = np.asarray(x), np.asarray(y)
        rng = np.random.default_rng(seed)
        w = rng.normal(0., .3, (x.shape[1], 16))
        b = np.zeros(16)
        v = rng.normal(0., .03, 16)
        for _ in range(400):
            h = np.tanh(x @ w+b)
            e = (h @ v-y)/len(y)
            g = e[:, None]*v*(1-h*h)
            w -= .08*(x.T @ g+.001*w)
            b -= .08*g.sum(0)
            v -= .08*(h.T @ e+.001*v)
        self.w, self.b, self.v = w, b, v

    def shortlist(self, shape, options, count=3):
        if type(count) is not int or not 1 <= count <= len(options):
            raise ValueError("invalid measurement budget")
        def predict(opt):
            x = np.asarray(features(shape, opt))
            return float(np.tanh(x @ self.w+self.b) @ self.v), opt
        return sorted(options, key=predict)[:count]
