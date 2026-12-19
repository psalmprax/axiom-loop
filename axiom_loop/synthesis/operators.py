"""Generate and independently check invertible expression contexts.

A context is a binary expression with one open operand. Compose contexts to
build a new unary operator. Every emitted program is expanded before judging.
"""
from fractions import Fraction as Q
from functools import lru_cache
import heapq
import math

import numpy as np

from ..core import IntegrityError
from scipy.spatial import cKDTree

from ..deep import laws
from ..domains import maggrav as mag
from ..research import verify


@lru_cache(maxsize=16)
def constants(nodes):
    """Values at (1,1) of positive expression trees within the size bound."""
    if nodes == 1:
        return (Q(1),)
    if nodes < 1 or nodes > 31 or nodes % 2 == 0:
        raise ValueError("odd node count required")
    return tuple(sorted({z for i in range(1, nodes-1, 2)
                         for a in constants(i) for b in constants(nodes-1-i)
                         for z in (a+b, a*b, a/b)}))


def splice(code, inner):
    for kind, other in reversed(code):
        if kind == 3:
            inner = (2, *other, *inner)
        elif kind in (0, 1, 2):
            inner = (kind, *inner, *other)
        else:
            raise ValueError("unknown context")
    return inner


def certify(code):
    """Verify a composed inverse as a rational identity using independent algebra."""
    au = mag._au()
    sp = au.sp
    x = sp.Symbol("unknown", positive=True)
    y = x
    values = []
    for kind, arg in code:
        tree = mag.to_tree(mag.to_answer(arg))
        au.validate(tree, 31)
        value = au.symbolic(tree)
        values.append((kind, value))
    for kind, a in reversed(values):
        y = (y+a, y*a, y/a, a/y)[kind]
    for kind, a in values:
        y = (y-a, y/a, y*a, a/y)[kind]
    return sp.cancel(y-x) == 0


@lru_cache(maxsize=1)
def siblings():
    atlas = laws.catalogue()
    examples = []
    for i in np.flatnonzero(atlas.size <= 7):
        tokens = atlas.tokens(i)
        vals = tuple(verify.rational(tokens, r, s) for r, s in mag.TRAIN_RS)
        examples.append((tokens, vals, bool(atlas.positive[i])))
    return examples


def complexity(v):
    return sum(math.log(a.numerator)+math.log(a.denominator) for a in v)


def residuals(vals, arg, positive):
    if all(x > a for x, a in zip(vals, arg)):
        yield 0, tuple(x-a for x, a in zip(vals, arg))
    yield 1, tuple(x/a for x, a in zip(vals, arg))
    if positive:
        yield 2, tuple(x*a for x, a in zip(vals, arg))
    yield 3, tuple(a/x for x, a in zip(vals, arg))


@lru_cache(maxsize=1)
def absolute_index():
    return cKDTree(laws.catalogue().values)


def join_beam(states, limit, observed, work):
    """Complete promising residuals with *two* subtrees using the inferred scale."""
    atlas = laws.catalogue()
    au = mag._au()
    index = absolute_index()
    small = np.flatnonzero(atlas.size <= 9)
    values = atlas.values[small]
    for inner, code, spent in states:
        if spent+15 > limit:
            continue
        target = np.array(inner, dtype=float)
        for op, missing in enumerate((target-values, target/values, target*values, values/target)):
            work["lookups"] += len(missing)
            dist, found = index.query(missing, distance_upper_bound=1e-8)
            for i in np.flatnonzero(np.isfinite(dist)):
                a, b = (small[i], found[i]) if op==3 else (found[i], small[i])
                if spent+atlas.size[a]+atlas.size[b]+1 > limit:
                    continue
                candidate = splice(code, (min(op, 2), *atlas.tokens(a), *atlas.tokens(b)))
                tree = mag.to_tree(mag.to_answer(candidate))
                try:
                    au.validate(tree, limit)
                except ValueError:
                    continue
                work["tested"] += 1
                if mag.train_interval(au, tree, observed) is not None:
                    if not certify(code):
                        raise IntegrityError("inverse identity failed")
                    return candidate, code, work
    return None, (), work


def invert(train, limit=31, width=32, rounds=6):
    """Infer a latent scale and undo outer operations on exact training rows."""
    if not 1 <= width <= 256 or not 1 <= rounds <= 12:
        raise ValueError("invalid beam size")
    atlas = laws.catalogue()
    y = tuple((Q(row[4])+Q(row[5]))/2 for row in train)
    if [(Q(row[2]), Q(row[3])) for row in train] != mag.TRAIN_RS or min(y) <= 0:
        raise ValueError("positive MAG training grid required")
    au = mag._au()
    observed = au.records([mag._dec(au, r) for r in train])
    candidates = ((tuple(z*c/y[2] for z in y), (), 0) for c in constants(limit) if y[2] <= 10*c)
    beam = heapq.nsmallest(width, candidates, key=lambda a: complexity(a[0]))
    seen = {v for v, _, _ in beam}
    work = dict(constants=len(constants(limit)), residuals=0, lookups=0, tested=0)
    reserve = []
    for _ in range(rounds):
        next_layer = []
        for vals, code, size in beam:
            for tokens, arg, positive in siblings():
                spent = size+1+len(tokens)
                if spent >= limit:
                    continue
                for kind, inner in residuals(vals, arg, positive):
                    work["residuals"] += 1
                    if inner in seen:
                        continue
                    seen.add(inner)
                    next_layer.append((inner, code+((kind, tokens),), spent))
        if not next_layer:
            break
        values = np.asarray([v for v, _, _ in next_layer], dtype=float)
        work["lookups"] += len(values)
        distances, indices = atlas.index.query(laws.normalized(values), k=8, distance_upper_bound=1e-8)
        hits = {}
        for i, j in zip(*np.where(np.isfinite(distances))):
            inner, code, size = next_layer[i]
            k = indices[i, j]
            if atlas.size[k] + size > limit or abs(float(inner[0]) - atlas.values[k, 0]) > 1e-8:
                continue
            hits[splice(code, atlas.tokens(k))] = code
        for answer in sorted(hits, key=lambda t: (len(t), t)):
            tree = mag.to_tree(mag.to_answer(answer))
            try:
                au.validate(tree, limit)
            except ValueError:
                continue
            work["tested"] += 1
            if mag.train_interval(au, tree, observed) is not None:
                if not certify(hits[answer]):
                    raise IntegrityError("inverse identity failed")
                return answer, hits[answer], work
        beam = heapq.nsmallest(width, next_layer, key=lambda a: complexity(a[0])+0.32*a[2])
        reserve.extend(beam)
    return join_beam(reserve, limit, observed, work)


def search(task):
    """Freeze a single prediction before evaluating holdout. Never retry a rejection."""
    answer, code, work = invert(task["train"])
    if answer:
        ok = verify.checker("mag", task, True)(answer)
        if ok != verify.replay("mag", task, answer):
            raise IntegrityError("verifier disagreement")
        if not ok:
            answer = None
    return answer, code, work
