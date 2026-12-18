"""APEDP-X: laws y = f(a, b) from noisy rows, judged by the project's own discovery path.

The model proposes formula structures with placeholder constants; APEDP-X's
``main_search.discover`` refits the constants, contests the candidates against
rivals on fresh measurements and runs its adequacy check. A proposal counts as
a verified solution only when APEDP-X confirms it, its adequacy check passes
and the law it names came from the model's proposals rather than the
project's own first pass.
"""
from __future__ import annotations

import os
import random
import sys
from typing import Any, Sequence

import numpy as np

from .. import vocab
from ..core import digest

ROOT = os.environ.get("AXIOM_LOOP_APEDP", "/home/claude/psalmprax/science")
PIN_FILES = ["apedp_dyn/discovery_l2/main_search.py", "apedp_dyn/discovery_l2/contrast_confirmation.py",
             "apedp_dyn/discovery_l2/contrast_resolution.py", "apedp_dyn/discovery_l2/confirmed_stop.py",
             "apedp_dyn/discovery_l2/exhaustive_search.py", "apedp_dyn/discovery_l2/guided_search.py",
             "apedp_dyn/grammar/proposer_interface.py"]
NAME = "apedp"
SYM = dict(zip(vocab.APEDP_IDS, ["+", "-", "*", "/", "exp", "log", "sin", "cos", "sqrt", "sq", "neg", "a", "b", "c"]))
ARITY = {t: (2 if SYM[t] in "+-*/" else 1 if SYM[t] in ("exp", "log", "sin", "cos", "sqrt", "sq", "neg") else 0)
         for t in vocab.APEDP_IDS}
MAX_NODES = 5
PLACEHOLDERS = [1.0, 0.5, 2.0, 1.5, 0.25, 3.0]   # distinct, so each constant is its own atom for the refit
OK_ACTIONS = ("confirmed", "equivalent_class", "unchallenged")
GRID = np.random.default_rng(9).uniform(1.0, 5.0, (200, 2))


def _import():
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from apedp_dyn.discovery_l2 import main_search
    from apedp_dyn.grammar.proposer_interface import CandidateProposal, ProposerBase
    return main_search, CandidateProposal, ProposerBase


def formula(tokens: Sequence[int]) -> str:
    it = iter(tokens)
    consts = iter(PLACEHOLDERS)

    def take() -> str:
        s = SYM[next(it)]
        if s in "+-*/":
            return f"({take()} {s} {take()})"
        if s == "sq":
            return f"({take()})**2"
        if s == "neg":
            return f"(-{take()})"
        if s in ("exp", "log", "sin", "cos", "sqrt"):
            return f"{s}({take()})"
        return repr(next(consts)) if s == "c" else s

    out = take()
    if next(it, None) is not None:
        raise ValueError("trailing tokens")
    return out


def _fn(expr: str):
    import sympy as sp
    e = sp.sympify(expr, locals={"a": sp.Symbol("a"), "b": sp.Symbol("b")})
    return e, sp.lambdify([sp.Symbol("a"), sp.Symbol("b")], e, "numpy")


def usable(tokens: Sequence[int]) -> str | None:
    """A formula worth sending: parses, depends on a or b, finite and not constant on the data range."""
    try:
        e, f = _fn(formula(tokens))
    except Exception:  # noqa: BLE001 - a malformed proposal is simply not sent
        return None
    if not e.free_symbols:
        return None
    with np.errstate(all="ignore"):
        v = np.asarray(f(GRID[:, 0], GRID[:, 1]))
    if np.iscomplexobj(v):
        return None
    v = np.broadcast_to(v.astype(float), (len(GRID),))
    if not np.all(np.isfinite(v)) or np.ptp(v) < 1e-9 * (1 + np.abs(v).max()):
        return None
    return str(e)


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------
def _random_tree(rng, size):
    if size == 1:
        return [rng.choice([t for t in vocab.APEDP_IDS if ARITY[t] == 0])]
    if size == 2 or rng.random() < 0.3:
        op = rng.choice([t for t in vocab.APEDP_IDS if ARITY[t] == 1])
        return [op, *_random_tree(rng, size - 1)]
    left = rng.randrange(1, size - 1)
    op = rng.choice([t for t in vocab.APEDP_IDS if ARITY[t] == 2])
    return [op, *_random_tree(rng, left), *_random_tree(rng, size - 1 - left)]


def _inner_constant(e, inside: bool = False) -> bool:
    """True if a fitted constant sits inside a function or power: beyond APEDP-X's scale-and-offset first pass."""
    import sympy as sp
    if isinstance(e, sp.Float):
        return inside and e not in (1, -1)
    inside = inside or isinstance(e, (sp.Function, sp.Pow))
    return any(_inner_constant(x, inside) for x in e.args)


def make_tasks(seed: int, n: int) -> list[dict]:
    import sympy as sp
    rng = random.Random(seed)
    tasks, seen = [], set()
    while len(tasks) < n:
        toks = _random_tree(rng, rng.randint(3, MAX_NODES))
        if usable(toks) is None:
            continue
        expr = sp.sympify(formula(toks))
        values = {}
        for f in sorted(expr.atoms(sp.Float), key=str):
            values[f] = sp.Float(round(rng.choice([-1, 1]) * rng.uniform(0.2, 2.0), 2))
        law = expr.xreplace(values)
        a, b = sp.Symbol("a"), sp.Symbol("b")
        if not law.free_symbols & {a, b} or str(law) in seen or not _inner_constant(law):
            continue
        fn = sp.lambdify([a, b], law, "numpy")
        drng = np.random.default_rng(rng.randrange(2 ** 31))
        X = drng.uniform(1.0, 5.0, (300, 2))
        pool = drng.uniform(1.0, 5.0, (600, 2))
        with np.errstate(all="ignore"):
            y = np.broadcast_to(np.asarray(fn(*X.T), float), (300,))
            yp = np.broadcast_to(np.asarray(fn(*pool.T), float), (600,))
        if not (np.all(np.isfinite(y)) and np.all(np.isfinite(yp))) or np.abs(y).max() > 1e6 or np.ptp(y) < 1e-3:
            continue
        noise_seed = int(drng.integers(2 ** 31))
        y = y * (1 + 0.01 * drng.standard_normal(300))
        seen.add(str(law))
        tasks.append({"X": X.round(6).tolist(), "y": y.tolist(), "pool": pool.round(6).tolist(),
                      "noise_seed": noise_seed, "hidden": {"law": str(law)}})
    return tasks


def key(task: dict) -> str:
    return digest([task["X"], task["y"]])


def _fingerprint(X: np.ndarray, y: np.ndarray) -> str:
    a, b = X[:, 0], X[:, 1]

    def r2(cols, target):
        A = np.column_stack([np.ones(len(target)), *cols])
        coef, *_ = np.linalg.lstsq(A, target, rcond=None)
        resid = target - A @ coef
        return coef, 1 - resid.var() / max(target.var(), 1e-300)

    ca = np.corrcoef(y, a)[0, 1]
    cb = np.corrcoef(y, b)[0, 1]
    _, lin = r2([a, b], y)
    _, quad = r2([a, b, a * b, a * a, b * b], y)
    parts = [f"c{ca:+.1f}{cb:+.1f}", f"r{lin:.2f},{quad:.2f}"]
    if np.all(y > 0):
        coef, loglog = r2([np.log(a), np.log(b)], np.log(y))
        _, semilog = r2([a, b], np.log(y))
        parts.append(f"l{coef[1]:+.1f}{coef[2]:+.1f},{loglog:.2f},{semilog:.2f}")
    elif np.all(y < 0):
        parts.append("n")
    else:
        parts.append("x")
    return " ".join(parts).replace("nan", "0")


def prompt_text(task: dict) -> str:
    return _fingerprint(np.asarray(task["X"]), np.asarray(task["y"]))


def problem(task: dict):
    import sympy as sp
    X = np.asarray(task["X"])
    pool = np.asarray(task["pool"])
    fn = sp.lambdify([sp.Symbol("a"), sp.Symbol("b")], sp.sympify(task["hidden"]["law"]), "numpy")
    noise = np.random.default_rng(task["noise_seed"])

    def measure(rows):
        # Fresh measurements at the rows APEDP-X asks for; the law stays hidden behind this call.
        rows = np.asarray(rows, dtype=int)
        v = np.broadcast_to(np.asarray(fn(*pool[rows].T), float), (len(rows),))
        return v * (1 + 0.01 * noise.standard_normal(len(rows)))

    return {"a": X[:, 0], "b": X[:, 1]}, np.asarray(task["y"]), pool, measure


# ---------------------------------------------------------------------------
# Proposer, verification
# ---------------------------------------------------------------------------
def make_proposer(formulas: Sequence[str]):
    _, CandidateProposal, ProposerBase = _import()

    class AxiomLoopProposer(ProposerBase):
        """Hands APEDP-X the model's formulas; acceptance stays with APEDP-X."""

        proposer_id = "axiom_loop"

        def fit_and_propose(self, train_data, target_col="__target__", guesses=()):
            return tuple(CandidateProposal(proposer_id=self.proposer_id, candidate_id=f"axl{i}", formula=f,
                                           strategy_archetype=None, declared_scale_invariant=False)
                         for i, f in enumerate(formulas))

    return AxiomLoopProposer()


def _shape(expr: str, X: np.ndarray, y: np.ndarray | None = None):
    """Predictions of expr on the grid, constants refit on (X, y) when given."""
    main_search, *_ = _import()
    import sympy as sp
    e = sp.sympify(expr, locals={"a": sp.Symbol("a"), "b": sp.Symbol("b")})
    if y is not None:
        e = main_search.polish(e, ["a", "b"], X, y)
    with np.errstate(all="ignore"):
        return np.broadcast_to(np.asarray(sp.lambdify([sp.Symbol("a"), sp.Symbol("b")], e, "numpy")(*GRID.T), float),
                               (len(GRID),))


def same_shape(u: np.ndarray, v: np.ndarray, tol: float = 1e-4) -> bool:
    if not (np.all(np.isfinite(u)) and np.all(np.isfinite(v))) or np.ptp(u) == 0 or np.ptp(v) == 0:
        return False
    return bool(abs(np.corrcoef(u, v)[0, 1]) > 1 - tol)


def judge(task: dict, proposals: Sequence[list[int]]) -> dict[str, Any]:
    main_search, *_ = _import()
    formulas, sources = [], []
    for toks in proposals:
        f = usable(toks)
        if f is not None and f not in formulas:
            formulas.append(f)
            sources.append(toks)
    X, y, pool, measure = problem(task)
    if not formulas:
        return {"verified": False, "correct": False, "answer": None, "action": "no_proposals", "law": None}
    try:
        r = main_search.discover(X, y, pool, measure, proposer=make_proposer(formulas), always_search=True)
    except (np.linalg.LinAlgError, ValueError, OverflowError, ZeroDivisionError) as exc:
        # APEDP-X's discover() can fail on a numerically extreme proposal (seen: LinAlgError from the
        # least-squares refit in contrast_confirmation.fit_candidate). That is no verdict, so no credit.
        return {"verified": False, "correct": False, "answer": None, "action": f"judge_error:{type(exc).__name__}",
                "law": None}
    verified = r.action in OK_ACTIONS and bool((r.adequacy or {}).get("passed")) and r.found_by == "search"
    answer = None
    if verified:
        dev = np.column_stack([X["a"], X["b"]])
        law = _shape(r.law, dev)
        for toks, f in zip(sources, formulas):
            if same_shape(_shape(f, dev, y), law):
                answer = toks
                break
        verified = answer is not None
    correct = verified and same_shape(_shape(r.law, None), _shape(task["hidden"]["law"], None))
    return {"verified": verified, "correct": correct, "answer": answer, "action": r.action, "law": r.law}


def propose(scorer, task: dict, k: int, explore: int = 0, rng: random.Random | None = None) -> list[list[int]]:
    from ..treesearch import top_k
    seen: set[str] = set()

    def keep(toks):
        f = usable(toks)
        if f is None or f in seen:
            return False
        seen.add(f)
        return True

    out = top_k(scorer, vocab.prompt_ids(NAME, prompt_text(task)), ARITY, MAX_NODES, k, keep)
    rng = rng or random.Random(0)
    tries = 0
    while explore and tries < 1000:
        tries += 1
        toks = _random_tree(rng, rng.randint(3, MAX_NODES))
        if keep(toks):
            out.append(toks)
            explore -= 1
    return out


def solve(scorer, task: dict, k: int = 8, explore: int = 0, seed: int = 0) -> dict:
    res = judge(task, propose(scorer, task, k, explore, random.Random(seed)))
    return {**res, "cost": 0 if res["verified"] else 1}


def render(answer: list[int]) -> str:
    return usable(answer) or formula(answer)


def recheck(task: dict, answer: list[int]) -> bool:
    return usable(answer) is not None
