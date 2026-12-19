"""Best-first search whose two decisions are rewritable rules, with every step charged in ticks.

A tick is one modelled microsecond of this implementation on the machine it was calibrated on
(scripts/calibrate.py writes the constants below). The model's own forward passes are charged,
so a learned model has to win at equal compute, not at an equal number of candidates.

How a search runs: partial answers wait in a queue ordered by the ``priority`` rule. Taking one
out costs a pop. A complete answer goes to the judge (a verify). An incomplete one is expanded:
the ``consult`` rule decides whether to ask the model for the next-token distribution at this exact
point (a forward pass). Otherwise the search falls back on the model's "bag" answer for the task
(which tokens the answer contains, regardless of position), fetched once, on first need, with a
single forward pass. Every legal token keeps at least ``EPS`` of the probability, so no answer is
ever unreachable.
"""
from __future__ import annotations

import functools
import heapq
import math
from dataclasses import dataclass, field
from typing import Callable, Sequence

import numpy as np

from . import rules

# calibrated by scripts/calibrate.py (modelled microseconds)
TICKS = {"pop": 4.0, "expand": 20.0, "fwd0": 140.0, "fwd_tok": 100.0}
EPS = 0.02


@dataclass(frozen=True)
class Grammar:
    ids: tuple[int, ...]      # vocabulary ids; a token's position here is its local index
    arity: tuple[int, ...]
    max_nodes: int


@dataclass
class TaskCtx:
    """One task, ready to search: prompt, grammar, the judge's check and its cost, plus caches."""
    domain: str
    prompt: list[int]
    grammar: Grammar
    verify: Callable[[tuple[int, ...]], bool]
    verify_ticks: float
    task: dict | None = None
    bag_prompt: list[int] | None = None
    dists: dict = field(default_factory=dict)      # scorer uid -> {partial answer -> distribution}
    verdicts: dict = field(default_factory=dict)   # complete answer -> judge verdict


@dataclass
class Result:
    solved: bool
    cost: float                # ticks used when solved; budget + 1 when not
    answer: tuple[int, ...] | None
    forwards: int
    verifies: int
    pops: int
    expands: int = 0
    fwd_tokens: int = 0


@functools.lru_cache(maxsize=None)
def _legal(grammar: Grammar) -> tuple[np.ndarray, ...]:
    """Tokens allowed for each amount of slack (nodes still available beyond the open slots)."""
    ar = np.asarray(grammar.arity)
    return tuple(np.flatnonzero(ar <= s) for s in range(int(ar.max()) + 1))


def fwd_ticks(tokens: int, factor: float, costs=TICKS) -> float:
    return costs["fwd0"] + costs["fwd_tok"] * tokens * factor


def search(ctx: TaskCtx, scorer, priority: Sequence[str], consult: Sequence[str], budget: float,
           eps: float = EPS, costs=TICKS) -> Result:
    g = ctx.grammar
    ar = np.asarray(g.arity)
    ids = g.ids
    legal_by_slack = _legal(g)
    top = len(legal_by_slack) - 1
    pri_fn, con_fn = rules.fn(tuple(priority)), rules.fn(tuple(consult))
    is_model = scorer.is_model
    cache = ctx.dists.setdefault(scorer.uid, {}) if is_model else None
    verdicts = ctx.verdicts
    prompt, plen = ctx.prompt, len(ctx.prompt)
    heap: list = []
    recs: list = []
    count = 0
    ticks = 0.0
    forwards = verifies = pops = expands = fwd_tokens = 0

    bag: list = []                                   # the bag distribution once fetched ([None] without a model)

    def expand(prefix, open_, L, U, l, H):
        nonlocal ticks, forwards, count, expands, fwd_tokens
        d = len(prefix)
        slack = g.max_nodes - d - open_
        if slack < 0:
            return
        legal = legal_by_slack[min(slack, top)]
        if not len(legal):
            return
        ticks += costs["expand"]
        expands += 1
        full = None
        if is_model and float(con_fn(L, l, float(d), float(open_), H, U)) > 0:
            full = cache.get(prefix)
            if full is None:
                full = cache[prefix] = scorer.dist(prompt + [ids[t] for t in prefix], ids)
            ticks += fwd_ticks(plen + d, scorer.factor, costs)
            forwards += 1
            fwd_tokens += plen + d
        elif is_model and ctx.bag_prompt is not None:
            if not bag:
                got = cache.get("bag")
                if got is None:
                    got = cache["bag"] = scorer.dist(ctx.bag_prompt, ids)
                bag.append(got)
                ticks += fwd_ticks(len(ctx.bag_prompt), scorer.factor, costs)
                forwards += 1
                fwd_tokens += len(ctx.bag_prompt)
            full = bag[0]
        if full is None:
            q = np.full(len(legal), 1.0 / len(legal))
        else:
            q = full[legal]
            total = q.sum()
            q = q / total if total > 0 else np.full(len(legal), 1.0 / len(legal))
            q = (1 - eps) * q + eps / len(legal)
        logq = np.log(q)
        h = float(-(q * logq).sum())
        u = U - math.log(len(legal))
        left = open_ - 1 + ar[legal]                       # open slots after each choice
        pri = np.asarray(pri_fn(L + logq, logq, d + 1.0, left.astype(float), h, u), float)
        pri = np.nan_to_num(np.broadcast_to(pri, (len(legal),)), nan=-1e18, posinf=1e18, neginf=-1e18)
        order = np.lexsort((left > 0, -pri))               # best first; on ties, complete answers first
        recs.append((prefix, open_, L, u, h, legal[order], logq[order], pri[order], (left > 0)[order]))
        heapq.heappush(heap, (-float(pri[order[0]]), bool(left[order[0]] > 0), count, len(recs) - 1, 0))
        count += 1

    with np.errstate(all="ignore"):
        expand((), 1, 0.0, 0.0, 0.0, math.log(len(legal_by_slack[min(g.max_nodes - 1, top)])))
        while heap and ticks < budget:
            _, _, _, ri, i = heapq.heappop(heap)
            ticks += costs["pop"]
            pops += 1
            prefix0, open0, L0, u, h, toks, logqs, pris, opens = recs[ri]
            if i + 1 < len(toks):      # siblings enter the queue one at a time, best first
                heapq.heappush(heap, (-float(pris[i + 1]), bool(opens[i + 1]), count, ri, i + 1))
                count += 1
            t = int(toks[i])
            prefix = prefix0 + (t,)
            open_ = open0 - 1 + int(ar[t])
            lq = float(logqs[i])
            if open_ == 0:
                ticks += ctx.verify_ticks
                verifies += 1
                ok = verdicts.get(prefix)
                if ok is None:
                    ok = verdicts[prefix] = bool(ctx.verify(prefix))
                if ok:
                    return Result(True, min(ticks, budget), prefix, forwards, verifies, pops, expands, fwd_tokens)
            else:
                expand(prefix, open_, L0 + lq, u, lq, h)
    return Result(False, budget + 1, None, forwards, verifies, pops, expands, fwd_tokens)
