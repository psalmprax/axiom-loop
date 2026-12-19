"""Exploratory law evolution and transfer, separate from the paired search gate."""
import random
from fractions import Fraction

import numpy as np

from ..model import UniformScorer
from ..domains import apedp, maggrav as mag
from . import verify


def translate(answer):
    """Map a rational tree into an APEDP template. Constants get refitted."""
    target = {name: tok for tok, name in apedp.SYM.items()}
    mapping = [target[name] for name in ("+", "*", "/", "c", "a", "b")]
    if len(answer) > apedp.MAX_NODES or any(not 0 <= t < 6 for t in answer):
        raise ValueError("outside transfer grammar")
    verify.rational(answer, Fraction(2), Fraction(1, 2))
    return [mapping[t] for t in answer]


def transfer_pool(index):
    """Use frequent verified fragments as arguments of fitted nonlinear models."""
    ops = {name: tok for tok, name in apedp.SYM.items()}
    out = {}
    for a in index.macros + index.answers:
        if len(a) > 5 or not ({4, 5} & set(a)):
            continue
        tree = translate(a)
        out[tuple(tree)] = None
        if len(tree) <= 3:
            for fn in ("sq", "log", "sqrt", "sin", "cos", "exp"):
                out[ops[fn], *tree] = None
        if len(out) >= 96:
            break
    return [list(t) for t in out]


def rank_templates(templates, X, y, limit=8):
    """Cheap, training-only screen. APEDP owns fitting and replication."""
    a, b = np.asarray(X).T
    target = np.asarray(y)-np.mean(y)
    ranked = []
    unary = {"sq": np.square, "log": np.log, "sqrt": np.sqrt, "sin": np.sin,
             "cos": np.cos, "exp": np.exp}
    binary = {"+": np.add, "*": np.multiply, "/": np.divide}
    with np.errstate(all="ignore"):
        for tokens in templates:
            best = 0.
            for c in (-1.5, -.5, .5, 1.5):
                stack = []
                for token in reversed(tokens):
                    op = apedp.SYM[token]
                    if op in binary:
                        stack.append(binary[op](stack.pop(), stack.pop()))
                    elif op in unary:
                        stack.append(unary[op](stack.pop()))
                    else:
                        stack.append({"a": a, "b": b, "c": c}[op])
                v = stack.pop()
                v = v-np.mean(v)
                norm = np.linalg.norm(v)
                if np.isfinite(norm) and norm > 0:
                    best = max(best, float(abs(v @ target)/norm))
            if best:
                ranked.append((best, tokens))
    return [tokens for _, tokens in sorted(ranked, reverse=True)[:limit]]


def evolve_law(train, fragments, seed, generations=8, width=32, limit=31):
    """Evolve exact programs using only visible intervals. Return one frozen prediction."""
    if not (1 <= generations <= 100 and 1 <= width <= 256 and 3 <= limit <= 31):
        raise ValueError("invalid evolution limits")
    rng = random.Random(seed)
    au = mag._au()
    rows = au.records([mag._dec(au, r) for r in train])
    if len({(d.r, d.s) for d in rows}) < 3 or any(d.low <= 0 for d in rows):
        raise ValueError("need three distinct positive conditions")
    # Use a scale-invariant residual to rank. Only exact interval intersection can win.
    mids = np.log([float((d.low+d.high)/2) for d in rows])
    leaves = [(3,), (4,), (5,)]
    library = leaves + list(fragments[:32])
    scores = {}
    history = []
    pool = library
    for generation in range(generations):
        proposals = set(pool)
        for parent in pool:
            for _ in range(10):
                right = rng.choice(library if rng.random() < .7 else pool)
                if rng.random() < .5:
                    tree = (rng.randrange(3), *parent, *right)
                else:
                    tree = (rng.randrange(3), *right, *parent)
                if len(tree) <= limit:
                    proposals.add(tree)
                at = rng.randrange(len(parent))
                mutated = parent[:at] + (rng.randrange(3) + 3*(parent[at] >= 3),) + parent[at+1:]
                proposals.add(mutated)
        for a in sorted(proposals):
            if a in scores or len(a) > limit:
                continue
            t = mag.to_tree(mag.to_answer(a))
            try:
                au.validate(t, limit)
            except ValueError:
                continue
            vals = [float(au.value(t, d.r, d.s)) for d in rows]
            if min(vals) <= 0:
                continue
            diff = mids - np.log(vals)
            scores[a] = float(np.mean((diff-diff.mean())**2))
        pool = sorted(scores, key=lambda a: (scores[a], len(a), a))[:width]
        history.append({"generation": generation+1, "tested": len(scores), "mse": scores[pool[0]]})
        for a in pool:
            if mag.train_interval(au, mag.to_tree(mag.to_answer(a)), rows) is not None:
                return a, history
    return pool[0], history


def transfer_audit(index, seed, n):
    templates = transfer_pool(index)
    rows = []
    for i, t in enumerate(apedp.make_tasks(seed, n)):
        proposed = rank_templates(templates, t["X"], t["y"])
        control = apedp.propose(UniformScorer(), t, len(proposed), 0, random.Random(seed+i))
        rows.append({"task": apedp.key(t), "transfer": apedp.judge(t, proposed),
                     "control": apedp.judge(t, control), "count": len(proposed)})
    return rows
