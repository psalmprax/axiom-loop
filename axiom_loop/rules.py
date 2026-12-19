"""Rules the loop runs on itself: short formulas, written in prefix form.

Two rules steer every search:

  priority  which candidate to try next (highest value first)
  consult   whether asking the model about a partial answer is worth its cost (value > 0: ask)

Both read the same six facts about a partial answer

  L  log-probability of the partial answer so far (<= 0)
  l  log-probability of its last token
  d  tokens written so far
  o  open slots still to fill
  H  uncertainty (entropy, nats) of the choice its last token came from
  U  log-probability the partial answer would have with no knowledge at all

and the constants 1 and 2. A rule has at most 7 nodes, so every rewrite stays readable.
The language has no way to name a judge, a task's answer, a test set or the ledger: a rule can
change how the loop searches, never how it is graded.
"""
from __future__ import annotations

import functools
import random
from typing import Sequence

import numpy as np

from . import vocab

OPS = ("+", "-", "*", "/", "min", "max")
LEAVES = ("L", "l", "d", "o", "H", "U", "1", "2")
NAMES = OPS + LEAVES                     # same order as vocab.SELF_OPS
ARITY = {n: (2 if n in OPS else 0) for n in NAMES}
MAX_NODES = 7
DEFAULT = {"priority": ("L",), "consult": ("1",)}
assert [f"s{n}" for n in NAMES] == vocab.SELF_OPS

Rule = tuple  # of names, prefix order


def valid(rule: Sequence[str]) -> bool:
    if not 1 <= len(rule) <= MAX_NODES or any(t not in ARITY for t in rule):
        return False
    need = 1
    for i, t in enumerate(rule):
        need += ARITY[t] - 1
        if need == 0:
            return i == len(rule) - 1
    return False


def nested(rule: Sequence[str]):
    it = iter(rule)

    def take():
        t = next(it)
        return (t, take(), take()) if ARITY[t] else t

    return take()


def flat(tree) -> Rule:
    return (tree[0], *flat(tree[1]), *flat(tree[2])) if isinstance(tree, tuple) else (tree,)


def render(rule: Sequence[str]) -> str:
    def show(t):
        if not isinstance(t, tuple):
            return t
        a, b = show(t[1]), show(t[2])
        return f"{t[0]}({a}, {b})" if t[0] in ("min", "max") else f"({a} {t[0]} {b})"

    out = show(nested(rule))
    return out[1:-1] if out.startswith("(") and out.endswith(")") else out


def _div(a, b):
    b = np.where(np.abs(b) < 1e-9, 1e-9, b)
    return a / b


def _source(t) -> str:
    if not isinstance(t, tuple):
        return {"1": "1.0", "2": "2.0"}.get(t, t)
    a, b = _source(t[1]), _source(t[2])
    if t[0] == "/":
        return f"_div({a}, {b})"
    if t[0] in ("min", "max"):
        return f"np.{t[0]}imum({a}, {b})"
    return f"({a} {t[0]} {b})"


@functools.lru_cache(maxsize=4096)
def fn(rule: Rule):
    """Compile a rule to a function of (L, l, d, o, H, U); arguments may be numbers or arrays."""
    if not valid(rule):
        raise ValueError(f"not a rule: {rule}")
    # the source is built only from the fixed names above
    return eval("lambda L, l, d, o, H, U: " + _source(nested(rule)), {"np": np, "_div": _div})  # noqa: S307


def to_ids(rule: Sequence[str]) -> list[int]:
    return [vocab.SELF_IDS[NAMES.index(t)] for t in rule]


def from_ids(ids: Sequence[int]) -> Rule:
    return tuple(NAMES[vocab.SELF_IDS.index(i)] for i in ids)


# -- proposals that need no model ------------------------------------------------------------
def _random_tree(rng: random.Random, size: int):
    if size == 1:
        return rng.choice(LEAVES)
    left = rng.randrange(1, size - 1, 2)
    return (rng.choice(OPS), _random_tree(rng, left), _random_tree(rng, size - 1 - left))


def random_rule(rng: random.Random) -> Rule:
    return flat(_random_tree(rng, rng.choice((3, 3, 3, 5, 5, 7))))


def _paths(t, here=()):
    yield here
    if isinstance(t, tuple):
        yield from _paths(t[1], here + (1,))
        yield from _paths(t[2], here + (2,))


def _get(t, path):
    for i in path:
        t = t[i]
    return t


def _set(t, path, new):
    if not path:
        return new
    parts = list(t)
    parts[path[0]] = _set(t[path[0]], path[1:], new)
    return tuple(parts)


def mutate(rule: Sequence[str], rng: random.Random) -> Rule:
    """One local edit: change a node, grow a leaf into an operation, or shrink an operation to a child."""
    tree = nested(rule)
    for _ in range(30):
        path = rng.choice(list(_paths(tree)))
        node = _get(tree, path)
        kind = rng.choice(("point", "grow", "shrink", "leaf"))
        if kind == "point":
            new = ((rng.choice([o for o in OPS if o != node[0]]), node[1], node[2]) if isinstance(node, tuple)
                   else rng.choice([x for x in LEAVES if x != node]))
        elif kind == "grow":
            leaf = rng.choice(LEAVES)
            new = (rng.choice(OPS), node, leaf) if rng.random() < 0.5 else (rng.choice(OPS), leaf, node)
        elif kind == "shrink":
            if not isinstance(node, tuple):
                continue
            new = rng.choice(node[1:])
        else:
            new = rng.choice(LEAVES)
        out = flat(_set(tree, path, new))
        if len(out) <= MAX_NODES and out != tuple(rule):
            return out
    return tuple(rule)


def steps(rule: Sequence[str], kind: str) -> list[Rule]:
    """Every small systematic move from a rule. For a priority rule: add or subtract one fact, weighted
    1, 2 or 4. For a consult rule: thresholds of one fact against 1 or 2, in both directions."""
    rule = tuple(rule)
    out = []
    if kind == "priority":
        for leaf in ("l", "d", "o", "H", "U"):
            for term in ((leaf,), ("*", "2", leaf), ("*", "2", "*", "2", leaf)):
                for op in ("+", "-"):
                    out.append((op, *rule, *term))
    else:
        for leaf in ("L", "l", "d", "o", "H", "U"):
            for c in ("1", "2"):
                out += [("-", leaf, c), ("-", c, leaf), ("+", leaf, c)]
    return [r for r in out if valid(r)]


# -- behaviour signatures: two rules that act the same are one proposal ---------------------
def _probes() -> dict[str, np.ndarray]:
    g = np.random.default_rng(12345)
    n = 62
    L = -g.uniform(0, 14, n)
    p = dict(L=L, l=L * g.uniform(0.1, 1.0, n), d=g.integers(1, 9, n).astype(float),
             o=g.integers(0, 5, n).astype(float), H=g.uniform(0, 3.2, n), U=-g.uniform(0, 25, n))
    roots = dict(L=[0, 0], l=[0, 0], d=[0, 0], o=[1, 1], H=[np.log(25), np.log(6)], U=[0, 0])
    return {k: np.concatenate([v, np.asarray(roots[k], float)]) for k, v in p.items()}


PROBES = _probes()


def signature(rule: Sequence[str], kind: str) -> tuple:
    """How a rule behaves on fixed probe points: the ordering it induces (priority) or its yes/no pattern (consult)."""
    with np.errstate(all="ignore"):
        v = np.broadcast_to(np.asarray(fn(tuple(rule))(**PROBES), float), (len(PROBES["L"]),))
    v = np.nan_to_num(v, nan=-1e18, posinf=1e18, neginf=-1e18)
    if kind == "consult":
        return tuple((v > 0).tolist())
    return tuple(np.unique(np.round(v, 9), return_inverse=True)[1].tolist())
