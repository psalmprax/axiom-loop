"""mag-grav OMEGA: exact rational-expression laws over (r, s), judged with the project's own arithmetic.

The project's ``propose`` enumerates every tree up to 7 nodes. Hidden laws here
go up to 9 nodes, past that enumeration, so a learned search order matters.
``verify`` applies the project's training-interval and held-out replay rules
to one tree; ``tests/test_domains.py`` checks it accepts exactly what the
project's ``propose`` and ``replay`` accept on 7-node tasks.
"""
from __future__ import annotations

import ast
import os
import random
import sys
from fractions import Fraction as Q

from .. import vocab
from ..core import digest

ROOT = os.environ.get("AXIOM_LOOP_MAGGRAV", "/home/claude/psalmprax/mag-grav")
PIN_FILES = ["omega/autonomous.py"]
NAME = "mag"
OPS = dict(zip(vocab.MAG_IDS, ["+", "*", "/", "1", "r", "s"]))
ARITY = {t: (2 if OPS[t] in "+*/" else 0) for t in vocab.MAG_IDS}
MAX_NODES = 9
TRAIN_RS = [(Q(r), s) for r in (1, 2, 4) for s in (Q(1, 4), Q(1, 2), Q(1))]
HOLD_RS = [(Q(r), s) for r in (3, 5) for s in (Q(1, 3), Q(3, 4))]
DELTA = Q(1, 100)


def _au():
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from omega import autonomous
    return autonomous


def to_tree(tokens):
    it = iter(tokens)

    def take():
        op = OPS[next(it)]
        return (op, take(), take()) if op in "+*/" else op

    t = take()
    if next(it, None) is not None:
        raise ValueError("trailing tokens")
    return t


def from_tree(t) -> list[int]:
    inv = {v: k for k, v in OPS.items()}
    return [inv[t[0]], *from_tree(t[1]), *from_tree(t[2])] if isinstance(t, tuple) else [inv[t]]


def _random_tree(rng, size):
    if size == 1:
        return rng.choice(("1", "r", "s"))
    left = rng.randrange(1, size - 1, 2)
    return (rng.choice("+*/"), _random_tree(rng, left), _random_tree(rng, size - 1 - left))


def _rows(au, law, scale, conds, tag):
    rows = []
    for i, (r, s) in enumerate(conds):
        v = scale * au.value(law, r, s)
        rows.append(au.Observation(f"{tag}{i}", "run", r, s, v * (1 - DELTA), v * (1 + DELTA)))
    return rows


def make_tasks(seed: int, n: int, max_nodes: int = MAX_NODES) -> list[dict]:
    au = _au()
    rng = random.Random(seed)
    tasks, seen = [], set()
    while len(tasks) < n:
        law = _random_tree(rng, rng.choices(range(3, max_nodes + 1, 2), weights=range(1, max_nodes // 2 + 1))[0])
        try:
            au.validate(law, max_nodes)
        except ValueError:
            continue
        expr = au.sp.cancel(au.symbolic(law))
        if not expr.free_symbols or str(expr) in seen:
            continue
        values = [au.value(law, r, s) for r, s in TRAIN_RS + HOLD_RS]
        if any(v <= 0 for v in values) or max(values) / min(values) > 10 ** 6:
            continue
        seen.add(str(expr))
        scale = Q(rng.randint(11, 99), 10)
        tasks.append({"train": [_enc(o) for o in _rows(au, law, scale, TRAIN_RS, "train-")],
                      "holdout": [_enc(o) for o in _rows(au, law, scale, HOLD_RS, "hold-")],
                      "hidden": {"law": repr(law), "scale": str(scale)}})
    return tasks


def _enc(o) -> list[str]:
    return [o.lab, o.run, str(o.r), str(o.s), str(o.low), str(o.high)]


def _dec(au, row):
    lab, run, *nums = row
    return au.Observation(lab, run, *map(Q, nums))


def key(task: dict) -> str:
    return digest(task["train"])


def prompt_text(task: dict) -> str:
    import math
    mids = [(Q(r[4]) + Q(r[5])) / 2 for r in task["train"]]
    return ",".join(f"{math.log2(m / mids[0]):+.1f}" for m in mids)


def train_interval(au, t, rows):
    """The project's propose() scale-interval rule, for one tree."""
    lo, hi = Q(-10), Q(10)
    for d in rows:
        v = au.value(t, d.r, d.s)
        if v:
            lo, hi = max(lo, d.low / v), min(hi, d.high / v)
        elif not d.low <= 0 <= d.high:
            return None
        if lo > hi:
            return None
    if lo > hi or lo == hi == 0:
        return None
    return lo, hi


def robust(au, t, scale, rows) -> bool:
    """The project's replay() held-out rule, for one tree."""
    lo, hi = scale
    e = au.sp.cancel(au.symbolic(t))
    for d in rows:
        v = Q(e.subs({au.R: au.sp.Rational(d.r), au.S: au.sp.Rational(d.s)}))
        l, h = min(lo * v, hi * v), max(lo * v, hi * v)
        if not d.low <= l <= h <= d.high:
            return False
    return True


def verify(task: dict, tokens) -> bool:
    au = _au()
    try:
        t = to_tree(tokens)
        au.validate(t, MAX_NODES)
    except (ValueError, KeyError, StopIteration):
        return False
    train = [_dec(au, r) for r in task["train"]]
    hold = [_dec(au, r) for r in task["holdout"]]
    au.records(train)
    au.records(hold)
    scale = train_interval(au, t, train)
    return scale is not None and robust(au, t, scale, hold)


def correct(task: dict, tokens) -> bool:
    au = _au()
    law = ast.literal_eval(task["hidden"]["law"])
    ratio = au.sp.cancel(au.symbolic(to_tree(tokens)) / au.symbolic(law))
    return not ratio.free_symbols


def solve(scorer, task: dict, budget: int) -> dict:
    from ..treesearch import search
    n, tree = search(scorer, vocab.prompt_ids(NAME, prompt_text(task)), ARITY, MAX_NODES, budget,
                     lambda toks: verify(task, toks))
    ok = tree is not None
    return {"cost": n if ok else budget + 1, "verified": ok, "correct": ok and correct(task, tree),
            "answer": tree if ok else None}


def render(answer: list[int]) -> str:
    return repr(to_tree(answer))


def recheck(task: dict, answer: list[int]) -> bool:
    return verify(task, answer)


# ---------------------------------------------------------------------------
# Equal-compute engine adapter (axiom_loop.engine)
# ---------------------------------------------------------------------------
from ..engine import Grammar, TaskCtx  # noqa: E402

LOCAL = list(OPS.values())               # local index -> symbol, same order as vocab.MAG_IDS
GRAMMAR = Grammar(ids=tuple(vocab.MAG_IDS), arity=tuple(ARITY[t] for t in vocab.MAG_IDS), max_nodes=MAX_NODES)
VERIFY_TICKS = 13.6                      # scripts/calibrate.py


def _tree_local(prefix):
    it = iter(prefix)

    def take():
        op = LOCAL[next(it)]
        return (op, take(), take()) if op in ("+", "*", "/") else op

    return take()


def context(task: dict) -> TaskCtx:
    au = _au()
    train = au.records([_dec(au, r) for r in task["train"]])
    hold = au.records([_dec(au, r) for r in task["holdout"]])

    def check(prefix):
        t = _tree_local(prefix)
        try:
            au.validate(t, MAX_NODES)
        except ValueError:
            return False
        scale = train_interval(au, t, train)
        return scale is not None and robust(au, t, scale, hold)

    text = prompt_text(task)
    return TaskCtx(NAME, vocab.prompt_ids(NAME, text), GRAMMAR, check, VERIFY_TICKS, task,
                   vocab.bag_prompt_ids(NAME, text))


def to_answer(prefix) -> list[int]:
    return [vocab.MAG_IDS[t] for t in prefix]


def bag_tokens(answer: list[int]) -> list[int]:
    return list(answer)


def to_local(answer) -> tuple[int, ...]:
    return tuple(vocab.MAG_IDS.index(t) for t in answer)


def novel_key(task: dict) -> str:
    """One measured task (law, scale and all). The same law can come back with another scale; the
    final report says how many test tasks had a prompt the model had already trained on."""
    return key(task)


def truth(task: dict, prefix) -> bool:
    """Audit only: is the answer the hidden law up to a constant factor?"""
    return correct(task, to_answer(prefix))


def dream(prefix, rng) -> dict | None:
    """A practice task made from a law of the loop's own choosing, measured with the project's arithmetic."""
    au = _au()
    law = _tree_local(prefix)
    try:
        au.validate(law, MAX_NODES)
    except ValueError:
        return None
    values = [au.value(law, r, s) for r, s in TRAIN_RS + HOLD_RS]
    if any(v <= 0 for v in values) or len(set(values)) == 1 or max(values) / min(values) > 10 ** 6:
        return None
    scale = Q(rng.randint(11, 99), 10)
    return {"train": [_enc(o) for o in _rows(au, law, scale, TRAIN_RS, "train-")],
            "holdout": [_enc(o) for o in _rows(au, law, scale, HOLD_RS, "hold-")],
            "hidden": {"law": repr(law), "scale": str(scale)}}
