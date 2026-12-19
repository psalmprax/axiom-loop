"""Bounded meet-in-the-middle search on one visible I/O pair.

One generator step per transition or emitted proposal, charged by the
controller. Equality on the selected pair never substitutes for the judge.
"""
from collections import defaultdict
from math import isqrt

from ..domains import nnps


def predecessors(y):
    """Selected exact preimages, including partial inverses on restricted ranges."""
    yield 0, y[::-1]
    yield 2, tuple(v-1 for v in y)
    yield 3, tuple(v+1 for v in y)
    yield 7, tuple(-v for v in y)
    yield 23, y[-1:] + y[:-1]
    yield 18, y[:1]+tuple(b-a for a, b in zip(y, y[1:]))
    for op, k in ((4, 2), (5, 3)):
        if all(v % k == 0 for v in y):
            yield op, tuple(v//k for v in y)
    if all(v >= 0 and isqrt(v)**2 == v for v in y):
        yield 8, tuple(isqrt(v) for v in y)


def search(task, macros, bound):
    """Explore a deduplicated backward frontier and a forward beam.

    Short and diverse paths survive even if different prefixes agree on one
    example. Empty tuples mark transitions without a proposed solution.
    """
    x, y = max(zip(task["ins"], task["outs"]), key=lambda p: (len(set(p[1])), len(p[1])))
    goal = tuple(y)
    backward = {goal: [()]}
    frontier = [(goal, ())]
    for _ in range(3):
        layer = []
        for state, suffix in frontier:
            for op, pre in predecessors(state):
                yield ()
                if pre not in backward:
                    backward[pre] = []
                    layer.append((pre, (op,)+suffix))
                if len(backward[pre]) < 2:
                    backward[pre].append((op,)+suffix)
        frontier = layer
    dsl, _ = nnps._import()
    # Diverse frequent fragments first, then all primitives.
    units = list(dict.fromkeys([(t,) for t in range(nnps.END)] + macros[:18]))
    queue = [((), x)]
    reached = defaultdict(int)
    for depth in range(bound):
        layer = []
        for path, xs in queue:
            for unit in units:
                yield ()
                program = path+unit
                if len(program) > bound:
                    continue
                out = dsl.run(unit, xs)
                if out is None or len(out) < len(goal):
                    continue
                key = tuple(out)
                for suffix in backward.get(key, ()):
                    if len(program)+len(suffix) <= bound:
                        yield program+suffix+(nnps.END,)
                if len(program) == bound or reached[key] >= 2:
                    continue
                reached[key] += 1
                residual = sum(abs(a-b)/(1+abs(b)) for a, b in zip(out, goal))
                rank = (abs(len(out)-len(goal)) + residual/max(1, len(goal))
                        + .05*len(program) + .2*(reached[key]-1))
                layer.append((rank, program, out))
        if not layer:
            break
        if depth == 0:
            queue = [(p, v) for _, p, v in layer]
        else:
            width = 12 if bound > 5 else 30
            queue = [(p, v) for _, p, v in sorted(layer)[:width]]
