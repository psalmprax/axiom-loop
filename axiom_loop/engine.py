"""Best-first search whose two decisions are rewritable rules, with every step charged in ticks.

A tick is one modelled microsecond of this implementation on the machine it was calibrated on
(scripts/calibrate.py writes the constants below). The model's own forward passes are charged,
so a learned model has to win at equal compute, not at an equal number of candidates.

Prices, lineage 2. Building the ordered list of next tokens for a state (a "template") is
charged apart from an expansion that reuses one, because it takes about ten times as long.
A model call is charged for the tokens that have to be run: the part of the query that the
previous model query of this search does not already begin with. That is what a scorer that
keeps the engine's cached prompt pays in real time (axiom_loop/representation/reuse.py),
and the charge is computed from the queries alone, so it does not depend on any cache. The
fixed part of a call grows with the model like the part per token, so both are multiplied
by the model's cost factor.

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

# calibrated by scripts/calibrate.py (modelled microseconds); see runs/calibration
TICKS = {"pop": 0.5, "expand": 2.5, "template": 32.0, "fwd0": 260.0, "fwd_tok": 100.0}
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
    fwd_tokens: int = 0        # tokens charged: for each model call, the part not shared with the call before
    retrieved: int = 0
    spent: float = 0.0  # actual ticks charged, including on failure
    templates: int = 0


@functools.lru_cache(maxsize=None)
def _legal(grammar: Grammar) -> tuple[np.ndarray, ...]:
    """Tokens allowed for each amount of slack (nodes still available beyond the open slots)."""
    ar = np.asarray(grammar.arity)
    return tuple(np.flatnonzero(ar <= s) for s in range(int(ar.max()) + 1))


def fwd_ticks(tokens: int, factor: float, costs=TICKS) -> float:
    return (costs["fwd0"] + costs["fwd_tok"] * tokens) * factor


def new_tokens(query: Sequence[int], previous: Sequence[int] | None) -> int:
    """How many tokens of `query` have to be run when the engine still holds `previous`. At least one."""
    if previous is None:
        return max(1, len(query))
    shared, limit = 0, min(len(query), len(previous))
    while shared < limit and query[shared] == previous[shared]:
        shared += 1
    return max(1, len(query) - shared)


def search(ctx: TaskCtx, scorer, priority: Sequence[str], consult: Sequence[str], budget: float,
           eps: float = EPS, costs=TICKS) -> Result:
    """Run in strict queue order. Never start an operation that cannot be paid for.

    A scorer may prepare a task-specific guide with a bounded shortlist and
    prefix distributions. Charge setup, pops, calls and checks even on replay.
    """
    if not math.isfinite(budget) or budget < 0 or not 0 < eps <= 1:
        raise ValueError("invalid budget or smoothing")
    if any(not math.isfinite(x) or x < 0 for x in (*costs.values(), ctx.verify_ticks)):
        raise ValueError("invalid operation cost")
    g = ctx.grammar
    ids, ar = g.ids, g.arity
    legal_by_slack = _legal(g)
    top = len(legal_by_slack) - 1
    pri_fn, con_fn = rules.fn(tuple(priority)), rules.fn(tuple(consult))
    is_model = scorer.is_model
    cache = ctx.dists.setdefault(scorer.uid, {}) if is_model else None
    prompt, plen = ctx.prompt, len(ctx.prompt)
    heap = []
    count = forwards = verifies = pops = expands = fwd_tokens = retrieved = built = 0
    ticks = 0.0
    tested = set()
    guide = None
    bag = None
    templates = {}
    previous = None                                # the last model query of this search

    def result(answer=None):
        return Result(answer is not None, ticks if answer is not None else budget + 1,
                      answer, forwards, verifies, pops, expands, fwd_tokens, retrieved, ticks, built)

    def pay(amount):
        nonlocal ticks
        if not math.isfinite(amount) or amount < 0:
            raise ValueError("invalid operation cost")
        if ticks + amount > budget:
            return False
        ticks += amount
        return True

    def judge(prefix):
        nonlocal verifies
        if not pay(ctx.verify_ticks):
            return result()
        verifies += 1
        if prefix not in ctx.verdicts:
            ctx.verdicts[prefix] = bool(ctx.verify(prefix))
        return result(prefix) if ctx.verdicts[prefix] else None

    if is_model and hasattr(scorer, "prepare"):
        if not pay(scorer.setup_ticks(ctx.domain)):
            return result()
        if "guide" not in cache:
            cache["guide"] = scorer.prepare(prompt, g)
        guide = cache["guide"]
        for prefix in guide.shortlist:
            if not pay(costs["pop"]):
                return result()
            pops += 1
            retrieved += 1
            tested.add(prefix)
            outcome = judge(prefix)
            if outcome is not None:
                return outcome

    def expand(prefix, open_, L, U, l, H):
        nonlocal forwards, count, expands, fwd_tokens, bag, previous, built
        d = len(prefix)
        slack = g.max_nodes - d - open_
        if slack < 0:
            return True
        legal = legal_by_slack[min(slack, top)]
        if not len(legal):
            return True
        if not pay(costs["expand"]):
            return False
        expands += 1
        exact = is_model and float(con_fn(L, l, float(d), float(open_), H, U)) > 0
        if exact or (is_model and ctx.bag_prompt is not None and bag is None):
            key = prefix if exact else "bag"
            if guide is not None:
                length, charge = (plen + d if exact else len(ctx.bag_prompt)), guide.call_ticks
            else:
                query = prompt + [ids[t] for t in prefix] if exact else ctx.bag_prompt
                length = new_tokens(query, previous)
                charge = fwd_ticks(length, scorer.factor, costs)
            if not pay(charge):
                return False
            forwards += 1
            fwd_tokens += length
            if guide is None:
                previous = query
            if key not in cache:
                if guide is not None:
                    cache[key] = guide.distribution(prefix) if exact else guide.bag
                else:
                    cache[key] = scorer.dist(query, ids)
            full = cache[key]
            if not exact:
                bag = full
        else:
            full = bag

        # Uniform and bag probabilities are constant within a search. All
        # priority inputs then depend only on this state, never on the prefix.
        state = (d, open_, L, U)
        template = None if exact else templates.get(state)
        if template is None:
            if not pay(costs["template"]):
                return False
            built += 1
            if full is None:
                q = np.full(len(legal), 1.0 / len(legal))
            else:
                q = full[legal]
                total = q.sum()
                if not np.isfinite(total) or (q < 0).any():
                    raise ValueError("invalid distribution")
                q = q / total if total > 0 else np.full(len(legal), 1.0 / len(legal))
                q = (1 - eps) * q + eps / len(legal)
            logq = np.log(q)
            h = float(-(q * logq).sum())
            u = U - math.log(len(legal))
            left = open_ - 1 + np.asarray(ar)[legal]
            pri = np.asarray(pri_fn(L + logq, logq, d + 1.0, left.astype(float), h, u), float)
            pri = np.nan_to_num(np.broadcast_to(pri, (len(legal),)), nan=-1e18, posinf=1e18, neginf=-1e18)
            order = np.lexsort((left > 0, -pri))
            template = u, h, legal[order], logq[order], pri[order], (left > 0)[order]
            if not exact and len(templates) < 512:
                templates[state] = template
        rec = (prefix, open_, L, *template)
        heapq.heappush(heap, (-float(template[4][0]), bool(template[5][0]), count, rec, 0))
        count += 1
        return True

    with np.errstate(all="ignore"):
        initial = legal_by_slack[min(g.max_nodes - 1, top)]
        if not len(initial) or not expand((), 1, 0.0, 0.0, 0.0, math.log(len(initial))):
            return result()
        while heap and pay(costs["pop"]):
            _, _, _, rec, i = heapq.heappop(heap)
            pops += 1
            prefix0, open0, L0, u, h, toks, logqs, pris, opens = rec
            if i + 1 < len(toks):
                heapq.heappush(heap, (-float(pris[i + 1]), bool(opens[i + 1]), count, rec, i + 1))
                count += 1
            t = int(toks[i])
            prefix = prefix0 + (t,)
            open_ = open0 - 1 + ar[t]
            if open_ == 0:
                if prefix not in tested:
                    outcome = judge(prefix)
                    if outcome is not None:
                        return outcome
            else:
                lq = float(logqs[i])
                if not expand(prefix, open_, L0 + lq, u, lq, h):
                    break
    return result()
