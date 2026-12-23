"""Experimental open list synthesis. The solver sees examples and optional paid labels only."""
from collections import Counter
from dataclasses import dataclass
from math import log1p
from functools import lru_cache
import numpy as np
from ..research.verify import execute


def apply(state, op):
    result = []
    for row in state:
        out = execute((op,), row)
        if out is None:
            return None
        result.append(tuple(out))
    return tuple(result)


def state_features(rows):
    flat = [x for row in rows for x in row]
    n = max(1, len(flat))
    return [len(flat)/len(rows)/9, len(set(flat))/n, sum(x < 0 for x in flat)/n,
            sum(x % 2 for x in flat)/n, sum(x == 0 for x in flat)/n,
            log1p(max(map(abs, flat), default=0))/10,
            sum(bool(r) and r[0] == max(r) for r in rows)/len(rows),
            sum(len(r) == len(set(r)) for r in rows)/len(rows)]


def describe(rows, goal, step, limit, op):
    # A length deficit cannot be repaired by any operation in this language.
    pairs = list(zip(rows, goal, strict=True))
    lengths = sum(len(x)-len(y) for x, y in pairs)/len(rows)
    miss = sum(x != y for x, y in pairs)/len(rows)
    distance = sum(sum(log1p(abs(i-j)) for i, j in zip(x, y))/max(1, len(y))
                   for x, y in pairs)/len(rows)
    u, v = state_features(rows), state_features(goal)
    return [lengths/9, miss, distance/10, step/limit, *u, *v,
            *(abs(a-b) for a, b in zip(u, v)), *(int(i == op) for i in range(24))]


def actions(rows, goal, depth, limit):
    for op in range(24):
        nxt = apply(rows, op)
        if nxt is not None and all(len(a) >= len(b) for a, b in zip(nxt, goal, strict=True)):
            yield op, nxt, describe(nxt, goal, depth, limit, op)


@dataclass
class Rank:
    predictor: object
    weights: np.ndarray

    def features(self, x):
        return np.column_stack((x, np.tanh(self.predictor.encode(x))))

    def score(self, x):
        return self.features(x) @ self.weights


def keep(order, candidates, width, diverse):
    """Reserve up to half of each beam for distinct length/last-operation families."""
    if not diverse or width <= 1:
        return order[:width]
    elite = (width+1)//2
    selected = list(order[:elite])
    def family(i):
        program, state = candidates[i]
        return tuple(map(len, state)), program[-1]
    groups = {family(i) for i in selected}
    rest = []
    for i in order[elite:]:
        key = family(i)
        if key in groups:
            rest.append(i)
        else:
            selected.append(i)
            groups.add(key)
            if len(selected) == width:
                break
    return (selected+rest)[:width]


def endings(goal, levels):
    """Bounded inverse search. Every proposed predecessor replays forward."""
    table, frontier, trials = {goal: ()}, [goal], 0
    for _ in range(levels):
        prev = []
        for state in frontier:
            for op in (0, 2, 3, 4, 5, 7, 18, 23):
                trials += 1
                if op == 18:
                    parent = tuple(r[:1]+tuple(b-a for a, b in zip(r, r[1:])) for r in state)
                elif op == 23:
                    parent = tuple(r[-1:]+r[:-1] for r in state)
                elif op in (4, 5):
                    parent = tuple(tuple(x//(op-2) for x in r) for r in state)
                else:
                    parent = apply(state, {0:0, 2:3, 3:2, 7:7}[op])
                if (parent is None or parent in table or any(abs(x) > 10**9 for r in parent for x in r)
                        or apply(parent, op) != state):
                    continue
                table[parent] = (op,)+table[state]
                prev.append(parent)
        frontier = prev
    return table, trials


@lru_cache(maxsize=1)
def affine_endings():
    """Shortest discovered affine suffix for each (slope, intercept)."""
    table = {(1, 0): ()}
    for size in range(10):
        for (m, b), word in list(table.items()):
            if len(word) != size:
                continue
            for op, u, v in ((2, 1, 1), (3, 1, -1), (4, 2, 0), (5, 3, 0), (7, -1, 0)):
                table.setdefault((u*m, u*b+v), word+(op,))
    return table


def complete(state, goal, remaining):
    """Solve the integer affine constraint exactly, including overflow replay."""
    if not remaining or any(len(x) != len(y) for x, y in zip(state, goal)):
        return None
    pairs = [(x, y) for a, b in zip(state, goal) for x, y in zip(a, b)]
    if not pairs:
        return None
    x0, y0 = pairs[0]
    m = 1
    for x, y in pairs:
        if x != x0:
            m, rem = divmod(y-y0, x-x0)
            if rem:
                return None
            break
    b = y0-m*x0
    if not m or any(m*x+b != y for x, y in pairs):
        return None
    word = affine_endings().get((m, b))
    if word and len(word) <= remaining and all(execute(word, x) == list(y) for x, y in zip(state, goal)):
        return word
    return None


def alignment(rows, goal):
    """Absolute correlation rewards structure before the final offset or sign is known."""
    pairs = [(x, y) for a, b in zip(rows, goal) for x, y in zip(a, b)]
    n = len(pairs)
    sx, sy = sum(x for x, _ in pairs), sum(y for _, y in pairs)
    xx = n*sum(x*x for x, _ in pairs)-sx*sx
    yy = n*sum(y*y for _, y in pairs)-sy*sy
    if not xx or not yy:
        return 0.
    return abs(n*sum(x*y for x, y in pairs)-sx*sy)/(xx*yy)**.5


def beam(inputs, outputs, *, width=16, depth=25, model=None, diverse=True, cap=32,
         visit=None, backward=0, affine=False):
    """Enumerate multiple fits, keeping different behaviors on unlabeled probes.

    visit is training/diagnostics only. No source path, hidden labels or oracle
    are available to ranking. The frontier is bounded by 24*width per level.
    """
    if type(diverse) is not bool or type(affine) is not bool:
        raise ValueError('search flags must be boolean')
    if any(type(x) is not int or not 1 <= x <= high
           for x, high in ((width, 4096), (depth, 25), (cap, 4096))):
        raise ValueError('invalid beam bounds')
    root, goal = tuple(map(tuple, inputs)), tuple(map(tuple, outputs))
    if (not 1 <= len(root) <= 256 or len(root) != len(goal)
            or any(len(r) > 9 or any(type(x) is not int or abs(x) > 10**9 for x in r)
                   for r in root+goal)):
        raise ValueError('bad examples')
    if type(backward) is not int or not 0 <= backward <= 5:
        raise ValueError('inverse depth must be 0..5')
    table, trials = endings(goal, min(depth-1, backward))
    frontier, answers = [((), root)], []
    probes = ((3, -1, 3, 5, 2, -4, 0), (-3, -5, 2, -1, 8, 4))
    seen = set()
    for level in range(1, depth+1):
        pool, features = [], []
        for prefix, rows in frontier:
            trials += 24
            for op, nxt, feature in actions(rows, goal, level, depth):
                prog = prefix+(op,)
                suffix = table.get(nxt)
                if affine and suffix is None:
                    suffix = complete(nxt, goal, depth-level)
                if suffix is not None and len(suffix)+level <= depth:
                    full = prog+suffix
                    if full not in answers:
                        answers.append(full)
                    if len(answers) == cap:
                        return answers, trials
                    if backward and nxt == goal:
                        continue
                # Preserve observationally different prefixes on visible ties.
                signature = tuple(tuple(a) if (a := execute(prog, q)) is not None else None
                                  for q in probes)
                key = nxt, signature
                if key not in seen:
                    seen.add(key)
                    pool.append((prog, nxt))
                    features.append(feature)
        if not pool:
            break
        x = np.asarray(features)
        score = model.score(x) if model is not None else -(4*x[:, 0]+x[:, 1]+3*x[:, 2])
        if affine:
            score = score + 2*np.array([alignment(r, goal) for _, r in pool])
        order = np.argsort(-score, kind='stable').tolist()
        indices = keep(order, pool, width, diverse)
        frontier = [pool[i] for i in indices]
        if visit is not None:
            visit(level, pool, x, indices)
    return answers, trials


def distinguish(programs, inputs, outputs, *, observe=None, budget=2, seed=0):
    """Acquire labels only when hypotheses disagree. Never declare equivalence."""
    if type(budget) is not int or not 0 <= budget <= 32:
        raise ValueError('invalid label budget')
    live = list(dict.fromkeys(tuple(p) for p in programs))
    if any(not 1 <= len(p) <= 25 or any(type(op) is not int or not 0 <= op < 24 for op in p)
           for p in live):
        raise ValueError('invalid candidate')
    examples = list(zip(inputs, outputs, strict=True))
    if not examples:
        raise ValueError('empty examples')
    live = [p for p in live if all(execute(p, x) == list(y) for x, y in examples)]
    rng = np.random.default_rng(seed)
    menu = [(7, 3, 5, 9, 1, 3, -1, 0, 6), (-2, -6, -4, 0, 8, 2, 4, 6, 8)]
    menu += [tuple(map(int, rng.integers(-9, 10, size=int(rng.integers(6, 10)))))
             for _ in range(30)]
    used = set(map(tuple, inputs))
    menu = list(dict.fromkeys(q for q in menu if q not in used))
    labels, cost = [], 0
    while observe is not None and len(live) > 1 and len(labels) < budget:
        best = None
        for q in menu:
            values = [execute(p, q) for p in live]
            cost += len(values)
            if None in values:
                continue
            counts = Counter(map(tuple, values))
            if len(counts) > 1:
                key = max(counts.values()), sum(v*v for v in counts.values()), q
                if best is None or key < best[0]:
                    best = key, q, values
        if best is None:
            break
        _, q, values = best
        menu.remove(q)
        y = observe(q)
        if y is None:
            # Unknown/undefined label consumes budget without excluding anyone.
            labels.append((q, None))
            continue
        y = tuple(y)
        if len(y) > 9 or any(type(v) is not int or abs(v) > 10**9 for v in y):
            raise ValueError('bad observation')
        labels.append((q, y))
        live = [p for p, v in zip(live, values) if tuple(v) == y]
    return dict(status='unique_in_beam' if len(live) == 1 else 'ambiguous' if live else 'no_fit',
                answer=live[0] if len(live) == 1 else None, remaining=len(live),
                queries=labels, evaluations=cost)


def solve(inputs, outputs, *, observe=None, budget=2, seed=0, challenge_first=False, **options):
    """Restart once if a new label falsifies every proposed program."""
    xs, ys = list(inputs), list(outputs)
    if type(challenge_first) is not bool or (challenge_first and not callable(observe)):
        raise ValueError('challenging the first fit needs a label provider')
    fits, work = beam(xs, ys, **options)
    if challenge_first:
        result = challenge(fits, xs, ys, observe=observe, budget=budget, seed=seed,
                           depth=options.get('depth', 25))
        return dict(first=fits[0] if fits else None, steps=work,
                    answer=result['provisional'] if result['status'] == 'unique_in_pool' else None,
                    **result)
    result = distinguish(fits, xs, ys, observe=observe, budget=budget, seed=seed)
    if result['status'] == 'no_fit' and result['queries']:
        for q, y in result['queries']:
            if y is not None:
                xs.append(q)
                ys.append(y)
        if len(xs) <= 256:
            retry, extra = beam(xs, ys, **options)
            work += extra
            old = result
            result = distinguish(retry, xs, ys, observe=observe,
                                  budget=budget-len(old['queries']), seed=seed+1)
            result['queries'] = old['queries']+result['queries']
            result['evaluations'] += old['evaluations']
    return dict(first=fits[0] if fits else None, steps=work, **result)


def challenge(programs, inputs, outputs, *, observe, budget=2, seed=0, rivals=96, depth=25):
    """Try to falsify the first fit using public-row-consistent one-edit rivals.

    A provisional result names its residual uncertainty. No hidden examples
    enter this function. Only independently supplied observations can disprove
    a candidate. The original set of programs is never padded with the source.
    """
    if type(rivals) is not int or not 1 <= rivals <= 512 or not callable(observe):
        raise ValueError('require a label provider and bounded rival count')
    if type(budget) is not int or not 0 <= budget <= 32:
        raise ValueError('invalid label budget')
    examples = [(tuple(x), tuple(y)) for x, y in zip(inputs, outputs, strict=True)]
    if not examples:
        raise ValueError('empty example set')
    def fits(p):
        return all(execute(p, x) == list(y) for x, y in examples)
    candidates = list(map(tuple, programs))
    if (type(depth) is not int or not 1 <= depth <= 25 or len(candidates) > 4096
            or any(not 1 <= len(p) <= depth or any(type(a) is not int or not 0 <= a < 24 for a in p)
                   for p in candidates)):
        raise ValueError('invalid program')
    pool = dict.fromkeys(p for p in candidates if fits(p))
    if not pool:
        return dict(status='no_fit', provisional=None, queries=[], remaining=0,
                    evaluations=0, mutations=0)
    p = next(iter(pool))
    def edits():
        for i in range(len(p)):
            if len(p) > 1:
                yield p[:i]+p[i+1:]
            for op in range(24):
                if p[i] != op:
                    yield p[:i]+(op,)+p[i+1:]
        if len(p) < depth:
            for i in range(len(p)+1):
                for op in range(24):
                    yield p[:i]+(op,)+p[i:]
    attempts, added = 0, 0
    for q in edits():
        attempts += 1
        if q not in pool and fits(q):
            pool[q] = None
            added += 1
            if added == rivals:
                break
    rng = np.random.default_rng(seed)
    menu = [(-3, -7, -5, -3, 0, 2, 8, 2, 4), (7, 3, 5, 9, 1, 3, -1, 0, 6)]
    for _ in range(30):
        menu.append(tuple(map(int, rng.integers(-9, 10, size=int(rng.integers(6, 10))))))
    used = {x for x, _ in examples}
    live = list(pool)
    labels, cost = [], 0
    for _ in range(budget):
        best = None
        for q in menu:
            if q in used:
                continue
            values = [execute(a, q) for a in live]
            cost += len(values)
            if None in values:
                continue
            counts = Counter(map(tuple, values))
            # If every rival agrees, stress length, parity and repeated values.
            key = max(counts.values()), sum(v*v for v in counts.values()), -len(q), -len(set(q)), q
            if best is None or key < best[0]:
                best = key, q, values
        if best is None:
            break
        _, q, values = best
        used.add(q)
        y = observe(q)
        if y is None:
            labels.append((q, None))
            continue
        y = tuple(y)
        if len(y) > 9 or any(type(v) is not int or abs(v) > 10**9 for v in y):
            raise ValueError('bad observation')
        labels.append((q, y))
        live = [a for a, v in zip(live, values) if tuple(v) == y]
        if not live:
            break
    # Keep a sample-consistent proposal separate from a unique survivor.
    return dict(status='no_fit' if not live else 'unique_in_pool' if len(live) == 1 else 'ambiguous',
                provisional=live[0] if live else None, queries=labels, remaining=len(live),
                evaluations=cost, mutations=attempts)
