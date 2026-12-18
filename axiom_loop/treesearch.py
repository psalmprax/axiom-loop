"""Best-first search over prefix-notation expression trees, guided by a scorer.

Used by the mag-grav and APEDP-X adapters. The grammar is enforced by masking:
at each step only tokens that keep the tree completable within the node
budget are offered. Smoothing with ``eps`` keeps every legal tree reachable,
so a bad model makes search slower, never incomplete.
"""
from __future__ import annotations

import heapq
import itertools
import math
from typing import Callable, Iterator, Sequence

from . import vocab


def best_first(scorer, prompt: list[int], arity: dict[int, int], max_nodes: int,
               eps: float = 0.02) -> Iterator[tuple[list[int], float]]:
    """Yield complete prefix trees (token lists) in order of model probability (most likely first)."""
    tokens = sorted(arity)
    tick = itertools.count()
    # state: (neg log p, tick, prefix, open slots)
    heap = [(0.0, next(tick), (), 1)]
    while heap:
        nlp, _, prefix, open_ = heapq.heappop(heap)
        if open_ == 0:
            yield list(prefix), nlp
            continue
        used = len(prefix)
        legal = []
        for t in tokens:
            nodes_after = used + 1
            open_after = open_ - 1 + arity[t]
            # every open slot needs at least one more (leaf) node
            if nodes_after + open_after <= max_nodes:
                legal.append(t)
        if not legal:
            continue
        p = scorer.dist(prompt + list(prefix), legal)
        for t, q in zip(legal, p):
            q = (1 - eps) * float(q) + eps / len(legal)
            heapq.heappush(heap, (nlp - math.log(q), next(tick), prefix + (t,), open_ - 1 + arity[t]))


def search(scorer, prompt: list[int], arity: dict[int, int], max_nodes: int, budget: int,
           check: Callable[[list[int]], bool], eps: float = 0.02) -> tuple[int | None, list[int] | None]:
    """Try trees in model order; return (candidates tried, tree) for the first that passes ``check``."""
    for n, (tree, _) in enumerate(best_first(scorer, prompt, arity, max_nodes, eps), start=1):
        if n > budget:
            break
        if check(tree):
            return n, tree
    return None, None


def top_k(scorer, prompt: list[int], arity: dict[int, int], max_nodes: int, k: int,
          keep: Callable[[list[int]], bool] = lambda t: True, eps: float = 0.02,
          max_tries: int = 5000) -> list[list[int]]:
    out = []
    for n, (tree, _) in enumerate(best_first(scorer, prompt, arity, max_nodes, eps)):
        if len(out) >= k or n >= max_tries:
            break
        if keep(tree):
            out.append(tree)
    return out


def to_nested(tokens: Sequence[int], arity: dict[int, int]):
    """Prefix token list -> nested tuples (token, child, ...)."""
    it = iter(tokens)

    def take():
        t = next(it)
        return (t, *(take() for _ in range(arity[t]))) if arity[t] else t

    tree = take()
    if next(it, None) is not None:
        raise ValueError("trailing tokens")
    return tree


def from_nested(tree, arity: dict[int, int]) -> list[int]:
    if isinstance(tree, tuple):
        return [tree[0], *(x for c in tree[1:] for x in from_nested(c, arity))]
    return [tree]
