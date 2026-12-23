"""Adaptive query selection for an ambiguous beam. No hidden examples in the policy."""
from collections import Counter
import math
import numpy as np

from ..research.verify import execute


def make_table(programs, inputs):
    """Stable categorical ids for each proposed list, using independent semantics."""
    if not 1 <= len(inputs) <= 256 or not 1 <= len(programs) <= 4096:
        raise ValueError("outside design limits")
    if any(not 1 <= len(p) <= 25 or any(type(k) is not int or not 0 <= k < 24 for k in p)
           for p in programs):
        raise ValueError("invalid beam")
    table = []
    for x in inputs:
        if len(x) > 9 or any(type(v) is not int or abs(v) > 10**9 for v in x):
            raise ValueError("invalid query")
        labels, row = {}, []
        for p in programs:
            out = execute(p, x)
            if out is None:
                raise ValueError("remove queries with overflow before planning")
            row.append(labels.setdefault(tuple(out), len(labels)))
        table.append(row)
    return np.array(table, dtype=np.int32)


def features(table, live, available, backend=None):
    """Recompute every split. Repeated syntax receives one vote per program."""
    rows = table[np.ix_(available, live)]
    n = len(live)
    parts = [list(Counter(r.tolist()).values()) for r in rows]
    scores = tuple((max(p), sum(k*(k-1)//2 for k in p)) for p in parts)
    if backend is not None and backend(rows.copy(), [0]*len(rows)) != scores:
        raise ArithmeticError("backend disagrees with categorical counts")
    feats = np.array([[(n-max(p))/n, 1-sum(k*k for k in p)/n**2, len(p)/n, p.count(1)/n,
                        -sum(k/n*math.log(k/n) for k in p)/max(1., math.log(n)), 1-p[0]/n]
                       for p in parts])
    return feats, scores


def recommend(programs, inputs, backend=None):
    """Return a minimax query index or None if none can distinguish the beam."""
    t = make_table(programs, inputs)
    _, scores = features(t, list(range(len(programs))), list(range(len(inputs))), backend)
    i = min(range(len(scores)), key=scores.__getitem__)
    return None if scores[i][0] == len(programs) else i


def policy(x, weights):
    z = x @ weights
    p = np.exp(z-z.max())
    return p/p.sum()


def episode(table, observe, mode, weights=None, rng=None, backend=None):
    """Two decisions, first consistent answer. Labels arrive only after selection.

    observe(index) supplies the realized categorical id. Training returns
    a sum of score-function gradients for the trajectory, or the supervised
    log likelihood gradient of the minimax teacher.
    """
    live, available = list(range(table.shape[1])), list(range(len(table)))
    gradient, queries = np.zeros(6), []
    for _ in range(2):
        if mode == "none" or len(live) <= 1 or not available:
            break
        x, scores = features(table, live, available, backend)
        best = min(range(len(scores)), key=scores.__getitem__)
        if scores[best][0] == len(live):
            break
        if mode == "random":
            pos = int(rng.integers(len(available)))
        elif mode == "random_split":
            pos = int(rng.choice([j for j, score in enumerate(scores) if score[0] < len(live)]))
        elif mode == "minimax":
            pos = best
        elif mode in ("sample", "imitate", "greedy"):
            p = policy(x, weights)
            pos = (best if mode == "imitate" else int(np.argmax(p)) if mode == "greedy" else
                   int(rng.choice(len(available), p=p)))
            gradient += x[pos] - p@x
        else:
            raise ValueError("unknown query policy")
        query = available.pop(pos)
        label = observe(query)
        queries.append(query)
        live = [i for i in live if table[query, i] == label]
        if not live:
            raise ValueError("oracle outside beam")
    return live[0], gradient, queries, len(live)


def leave_one_out(rewards, gradients):
    """REINFORCE with the other trajectories on the same task as the baseline."""
    r, g = np.asarray(rewards, float), np.asarray(gradients, float)
    if r.ndim != 1 or len(r) < 2 or g.shape != (len(r), 6) or not np.isfinite(r).all() or not np.isfinite(g).all():
        raise ValueError("invalid rollout group")
    return ((len(r)*r-r.sum())/(len(r)-1)) @ g / len(r)
