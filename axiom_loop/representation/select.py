"""Choosing a representation, and learning which one to try first (workstreams W01, W09, W17).

A problem is offered to a set of transformations. Each either does not apply, fails its own
independent check, or returns a verified cheaper description. `Selector` learns from those
outcomes which transformation to try first. It keys its experience on the mathematical
shape of the problem, not on the field it came from, so what it learns on mechanical
oscillators carries over to circuits and waveguides, which share that shape.

`choose` is the roadmap's objective: among verified descriptions within an error bound it
minimizes a weighted sum of compute, memory, error and the one-off cost of finding and
checking the description.

Costs are nominal operation counts, stated per transformation. They rank descriptions of
one problem; they are not timings. Each description can also be run, so `choose(by="time")`
decides by stopwatch and `counts_against_time` reports where the two orders differ.
"""
from dataclasses import dataclass, field
import ast
import functools
import math
import random
import time
from typing import Callable

import numpy as np
import sympy as sp

from . import modes, tensors, transfer, variables
from .verdict import Verdict

SUBSTEPS = 20            # steps a coupled integration takes per output sample
TRIG = 10                # nominal cost of one sine or cosine, in multiplications
STEP = 0.002             # time between output samples when a description is actually run


@dataclass
class Problem:
    domain: str          # where it came from: mechanics, circuits, optics, ...
    kind: str            # what is asked: evolve, power, apply, solve
    data: dict = field(repr=False)


@dataclass
class Attempt:
    transformation: str
    verdict: Verdict | None          # None: the transformation does not apply to this problem
    cost_before: float = 0.0
    cost_after: float = 0.0          # compute each time the new description is used
    detail: dict = field(default_factory=dict)
    memory: float = 0.0              # coefficients the new description stores
    checking: float = 0.0            # finding the description and checking it, paid once
    before: Callable | None = field(default=None, repr=False, compare=False)     # computes the answer as posed
    after: Callable | None = field(default=None, repr=False, compare=False)      # the same answer, new description
    seconds: tuple | None = field(default=None, repr=False, compare=False)       # filled in by `measure`

    @property
    def gain(self) -> float:
        if self.verdict is None or not self.verdict.ok or not 0 < self.cost_after < self.cost_before:
            return 0.0
        return 1 - self.cost_after / self.cost_before


def posed(problem: Problem):
    """Nominal compute and memory of the problem as it was posed."""
    d = problem.data
    if "stiffness" in d or "generator" in d:
        n = len(d["stiffness"] if "stiffness" in d else d["generator"])
        return d["steps"] * SUBSTEPS * n * n, (2 if "stiffness" in d else 1) * n * n
    if "phases" in d:
        return len(d["amplitudes"][0]) * (2 + TRIG), 4 * len(d["amplitudes"][0])
    if "matrix" in d:
        return d["matrix"].size, d["matrix"].size
    if "rate" in d:
        return 4 * d["steps"], 1
    raise ValueError("unknown kind of problem")


def collective(problem: Problem) -> Attempt:
    """Linear dynamics: decouple once, then advance each mode on its own."""
    d = problem.data
    if "stiffness" in d:
        mass, stiffness = d["mass"], d["stiffness"]
        _, shapes = modes.normal_modes(mass, stiffness)
        verdict = modes.verify(mass, stiffness, shapes)
    elif "generator" in d:
        generator = np.asarray(d["generator"], float)
        _, shapes = np.linalg.eigh(generator)
        verdict = modes.verify(np.eye(len(generator)), generator, shapes)
    else:
        return Attempt("collective coordinates", None)
    n = len(shapes)
    mass, stiffness = (d["mass"], d["stiffness"]) if "stiffness" in d else (np.eye(n), np.asarray(d["generator"], float))
    decomposition = modes.normal_modes(mass, stiffness)
    start, rest, times = np.ones(n), np.zeros(n), STEP * np.arange(d["steps"])       # the first sample is the start
    # Per output sample: advance n modes, then map back to the original coordinates.
    return Attempt("collective coordinates", verdict, posed(problem)[0], d["steps"] * (n + n * n),
                   memory=n * n + n, checking=5 * n ** 3,
                   before=lambda: modes.integrate(mass, stiffness, start, rest, times, SUBSTEPS),
                   after=lambda: modes.evolve(mass, stiffness, start, rest, times, decomposition))


def phasor(problem: Problem) -> Attempt:
    """A product of amplitudes times the sine or cosine of a phase difference, without trigonometry."""
    d = problem.data
    if "phases" not in d:
        return Attempt("complex amplitudes", None)
    (a, b), (t1, t2) = d["amplitudes"], d["phases"]
    re1, im1, re2, im2 = a * np.cos(t1), a * np.sin(t1), b * np.cos(t2), b * np.sin(t2)
    if d["part"] == "im":
        direct, fast = a * b * np.sin(t1 - t2), transfer.im_product(re1, im1, re2, im2)
    else:
        direct, fast = a * b * np.cos(t1 - t2), re1 * re2 + im1 * im2
    error = float(abs(direct - fast).max() / max(abs(direct).max(), 1e-300))
    verdict = Verdict("measured" if error < 1e-9 else "refuted", "largest difference from the trigonometric form", error)
    trig = np.sin if d["part"] == "im" else np.cos
    product = (lambda: transfer.im_product(re1, im1, re2, im2)) if d["part"] == "im" else (lambda: re1 * re2 + im1 * im2)
    return Attempt("complex amplitudes", verdict, posed(problem)[0], len(a) * 2, memory=4 * len(a),
                   checking=len(a) * (2 + 5 * TRIG), before=lambda: a * b * trig(t1 - t2), after=product)


def structures(problem: Problem):
    """Every verified representation of the problem's matrix, fewest multiplications first."""
    w = problem.data["matrix"]
    vectors = np.random.default_rng(0).standard_normal((8, w.shape[1]))
    return [Attempt("structured matrix", verdict, w.size, form.multiplications, dict(form=form.name),
                    memory=form.parameters, checking=w.size * min(w.shape) + 16 * (w.size + form.multiplications),
                    before=lambda: np.array([w @ x for x in vectors]),
                    after=lambda form=form: np.array([form.apply(x) for x in vectors]))
            for form, verdict in tensors.search(w, problem.data.get("tolerance", 0.0))]


def structured(problem: Problem) -> Attempt:
    """A matrix applied to many vectors: use the cheapest verified representation."""
    if "matrix" not in problem.data:
        return Attempt("structured matrix", None)
    return structures(problem)[0]


ALLOWED = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub,
           ast.Constant, ast.Name, ast.Load, ast.Call)
FUNCTIONS = {"log": sp.log, "exp": sp.exp, "sin": sp.sin, "cos": sp.cos, "sqrt": sp.sqrt}


def rate_law(text):
    """A rate law in x from its text. Only arithmetic and a few named functions are accepted."""
    for node in ast.walk(ast.parse(text, mode="eval")):
        fine = isinstance(node, ALLOWED)
        if isinstance(node, ast.Constant):
            fine = type(node.value) in (int, float)
        elif isinstance(node, ast.Name):
            fine = node.id == "x" or node.id in FUNCTIONS
        elif isinstance(node, ast.Call):
            fine = isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS and not node.keywords
        if not fine:
            raise ValueError(f"not a rate law in x: {text!r}")
    x = sp.Symbol("x", positive=True)
    return sp.sympify(text, locals={"x": x, **FUNCTIONS}), x


@functools.lru_cache(maxsize=None)
def _linear_form(rate_text):
    """The linearizing variable of a rate law, the law as a function and its closed-form solution from x(0) = 1."""
    rate, x = rate_law(rate_text)
    family = {"x**(-1)": 1 / x, "x**(-2)": x ** -2, "log(x)": sp.log(x)}
    hits = variables.linearize(rate, x, family)
    if not hits:
        return None, None, None
    t = sp.Symbol("t", positive=True)
    solution, verdict = variables.closed_form(rate, x, sp.Integer(1), t, family)
    if not verdict.ok:
        return None, None, None
    return hits[0]["name"], sp.lambdify(x, rate, "math"), sp.lambdify(t, solution, "math")


def _stepped(rate, steps):
    """x(steps * STEP) from x(0) = 1 by the classical fourth-order method: the answer as posed."""
    x = 1.0
    for _ in range(steps):
        k1 = rate(x)
        k2 = rate(x + STEP / 2 * k1)
        k3 = rate(x + STEP / 2 * k2)
        k4 = rate(x + STEP * k3)
        x += STEP / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return x


def linearizing(problem: Problem) -> Attempt:
    """A nonlinear growth law: a change of variable makes it linear, so it has a closed form."""
    d = problem.data
    if "rate" not in d:
        return Attempt("linearizing variable", None)
    name, rate, solution = _linear_form(d["rate"])
    if name is None:
        return Attempt("linearizing variable", Verdict("refuted", "no linearizing change of variable in the family"))
    verdict = Verdict("proved", f"u = {name} obeys a linear equation, proved symbolically")
    steps = d["steps"]
    return Attempt("linearizing variable", verdict, posed(problem)[0], 8, dict(variable=name), memory=2, checking=100,
                   before=lambda: _stepped(rate, steps), after=lambda: solution(steps * STEP))


TRANSFORMS = {"collective coordinates": collective, "complex amplitudes": phasor,
              "structured matrix": structured, "linearizing variable": linearizing}


def descriptions(problem: Problem):
    """The problem as posed, then every verified description that a transformation offers."""
    compute, memory = posed(problem)
    out = [Attempt("as posed", Verdict("proved", "the problem itself"), compute, compute, memory=memory)]
    for name, transform in TRANSFORMS.items():
        offers = structures(problem) if name == "structured matrix" and "matrix" in problem.data else [transform(problem)]
        out += [a for a in offers if a.verdict is not None and a.verdict.ok and a.detail.get("form") != "dense"]
    return out


def measure(attempt: Attempt, repeats: int = 5, tolerance: float = 1e-3):
    """Run both descriptions: best seconds as posed, best seconds in the new description, and
    whether the two answers agree within the tolerance. The result is kept on the attempt."""
    if attempt.before is None or attempt.after is None:
        raise ValueError("this description cannot be run")
    times, answers = [], []
    for run in (attempt.before, attempt.after):
        best = math.inf
        for _ in range(repeats):
            start = time.perf_counter()
            answer = run()
            best = min(best, time.perf_counter() - start)
        times.append(best)
        answers.append(np.asarray(answer, float))
    scale = max(float(np.abs(answers[0]).max()), 1e-300)
    agree = answers[0].shape == answers[1].shape and float(np.abs(answers[0] - answers[1]).max()) <= tolerance * scale
    attempt.seconds = (times[0], times[1], bool(agree))
    return attempt.seconds


def objective(attempt: Attempt, weights, by: str = "count"):
    """The roadmap's weighted sum: compute, memory, error, and the cost of finding and checking.

    By count, compute is the nominal number of operations; by time, it is measured seconds."""
    alpha, beta, gamma, delta = weights
    compute = attempt.cost_after if by == "count" else attempt.seconds[1]
    return alpha * compute + beta * attempt.memory + gamma * attempt.verdict.error + delta * attempt.checking


def choose(problem: Problem, weights=(1.0, 0.0, 0.0, 0.0), epsilon=1e-6, by: str = "count", repeats: int = 5) -> Attempt:
    """Among verified descriptions whose error is at most epsilon, the one with the smallest weighted sum.

    The problem as posed is always a candidate, with no error and nothing to check, and it wins
    ties. With a weight on checking, a transformation has to earn back its one-off cost. With
    by="time" every candidate is run: its compute is the measured time, and a candidate whose
    answer differs from the answer as posed is dropped."""
    if by not in ("count", "time"):
        raise ValueError("choose by count or by time")
    allowed = [a for a in descriptions(problem) if a.verdict.error <= epsilon]
    if by == "time":
        posed_seconds, kept = None, []
        for attempt in allowed[1:]:
            before, _, agree = measure(attempt, repeats)
            posed_seconds = before if posed_seconds is None else min(posed_seconds, before)
            if agree:
                kept.append(attempt)
        if posed_seconds is None:
            return allowed[0]
        allowed[0].seconds = (posed_seconds, posed_seconds, True)
        allowed = [allowed[0], *kept]
    return min(allowed, key=lambda a: objective(a, weights, by))


def measured_gain(attempt: Attempt, repeats: int = 3) -> float:
    """The share of time the new description saves, or 0 if it is not verified, not faster or not the same answer."""
    if attempt.verdict is None or not attempt.verdict.ok or attempt.before is None:
        return 0.0
    before, after, agree = measure(attempt, repeats)
    return 1 - after / before if agree and after < before else 0.0


def counts_against_time(seed: int = 0, n: int = 60, repeats: int = 5):
    """For a stream of problems: does the description with the fewest operations also run fastest?

    Returns, per shape of problem, how often the two choices agree and the measured speed of
    the counted choice against the problem as posed."""
    rows = {}
    for problem in stream(seed, n):
        counted, timed = choose(problem), choose(problem, by="time", repeats=repeats)
        speed = 1.0
        if counted.transformation != "as posed":
            before, after, _ = measure(counted, repeats)
            speed = before / after
        row = rows.setdefault(shape(problem)[1], dict(problems=0, same_choice=0, speeds=[]))
        row["problems"] += 1
        row["same_choice"] += ((counted.transformation, counted.detail.get("form"))
                               == (timed.transformation, timed.detail.get("form")))
        row["speeds"].append(speed)
    return {name: dict(problems=row["problems"], same_choice=row["same_choice"],
                       slowest=float(min(row["speeds"])), median=float(np.median(row["speeds"])),
                       fastest=float(max(row["speeds"]))) for name, row in rows.items()}


def shape(problem: Problem):
    """The mathematical shape of a problem, with no reference to its field of origin."""
    d = problem.data
    if "stiffness" in d or "generator" in d:
        return (problem.kind, "linear dynamics")
    if "phases" in d:
        return (problem.kind, "amplitudes and phases")
    if "matrix" in d:
        return (problem.kind, "matrix")
    if "rate" in d:
        return (problem.kind, "scalar rate law")
    return (problem.kind, "other")


class Selector:
    """Tries transformations in an order learned from verified outcomes (upper confidence bound)."""

    def __init__(self, by="shape", seed=0, names=tuple(TRANSFORMS)):
        if by not in ("shape", "domain"):
            raise ValueError("key experience by shape or by domain")
        self.by, self.names, self.stats, self.seen = by, tuple(names), {}, {}
        self.rng = random.Random(seed)                   # untried transformations are tried in random order

    def key(self, problem):
        return shape(problem) if self.by == "shape" else (problem.kind, problem.domain)

    def order(self, problem):
        key = self.key(problem)
        total = self.seen.get(key, 0)

        def score(name):
            tries, gain = self.stats.get((key, name), (0, 0.0))
            if tries == 0:
                return (1, self.rng.random())            # untried: after anything known to work
            return (2 if gain > 0 else 0, gain / tries + math.sqrt(2 * math.log(total + 1) / tries))
        return sorted(self.names, key=score, reverse=True)

    def solve(self, problem, budget=None, learn=True, by="count"):
        """Up to `budget` attempts. Returns (best verified attempt or None, attempts made).

        By count a transformation succeeds when it needs fewer operations; by time, when it
        runs faster on the stopwatch and gives the same answer."""
        key, attempts, best = self.key(problem), [], None
        if learn:
            self.seen[key] = self.seen.get(key, 0) + 1
        for name in self.order(problem)[:budget]:
            attempt = TRANSFORMS[name](problem)
            attempts.append(attempt)
            gained = attempt.gain if by == "count" else measured_gain(attempt)
            if learn:
                tries, gain = self.stats.get((key, name), (0, 0.0))
                self.stats[key, name] = (tries + 1, gain + gained)
            if gained > 0:
                best = attempt
                break
        return best, attempts


# -- problems from several fields ----------------------------------------------------------------------------------
def _chain(rng, n):
    coupling = rng.uniform(0.2, 1.0, n - 1)
    k = np.diag(rng.uniform(1.0, 2.0, n))
    for i, c in enumerate(coupling):
        k[i, i] += c
        k[i + 1, i + 1] += c
        k[i, i + 1] = k[i + 1, i] = -c
    return k


def make(domain, kind, rng):
    """One problem. Fields with the same kind share a mathematical shape but not their quantities."""
    n = int(rng.integers(3, 7))
    if kind == "evolve":
        if domain == "mechanics":                        # masses joined by springs
            data = dict(mass=np.diag(rng.uniform(0.5, 2.0, n)), stiffness=_chain(rng, n))
        elif domain == "circuits":                       # loops coupled by mutual inductance
            mutual = rng.uniform(-0.15, 0.15, (n, n))
            data = dict(mass=np.diag(rng.uniform(1.0, 2.0, n)) + (mutual + mutual.T) / 2,
                        stiffness=np.diag(1 / rng.uniform(0.5, 2.0, n)))
        else:                                            # optics: waveguides exchanging amplitude, first order
            data = dict(generator=_chain(rng, n))
        return Problem(domain, kind, dict(data, steps=int(rng.integers(200, 2000))))
    if kind == "power":
        m = 64
        part = {"mechanics": "im", "circuits": "re", "optics": "re"}[domain]
        return Problem(domain, kind, dict(amplitudes=(rng.uniform(0.5, 2, m), rng.uniform(0.5, 2, m)),
                                          phases=(rng.uniform(-np.pi, np.pi, m), rng.uniform(-np.pi, np.pi, m)),
                                          part=part))
    if kind == "apply":
        if domain == "signal":
            c, i = rng.standard_normal(32), np.arange(32)
            w = c[(i[:, None] - i[None, :]) % 32]
        elif domain == "learning":
            w = rng.standard_normal((40, 3)) @ rng.standard_normal((3, 30))
        else:                                            # networks: few links
            w = rng.standard_normal((40, 40)) * (rng.random((40, 40)) < 0.05)
        return Problem(domain, kind, dict(matrix=w))
    if kind == "solve":
        rate = {"ecology": "3*x*(1 - x/7)", "chemistry": "-2*x**2", "economics": "x*log(5/x)"}[domain]
        return Problem(domain, kind, dict(rate=rate, steps=int(rng.integers(200, 2000))))
    raise ValueError(kind)


FIELDS = {"evolve": ("mechanics", "circuits", "optics"), "power": ("mechanics", "circuits", "optics"),
          "apply": ("signal", "learning", "networks"), "solve": ("ecology", "chemistry", "economics")}


def stream(seed, n):
    rng = np.random.default_rng(seed)
    kinds = list(FIELDS)
    return [make(str(rng.choice(FIELDS[kind])), kind, rng) for kind in rng.choice(kinds, n)]


def adaptive_experiment(seed=0, n=200, budget=1, by="count"):
    """Equal attempts per problem: a learned order against a random one and a fixed one.

    By count a success is a description with fewer operations; by time, one that runs faster."""
    problems = stream(seed, n)
    learned, picker = Selector(seed=seed), random.Random(seed)
    names = list(TRANSFORMS)
    rows = []

    def gain(name, problem):
        attempt = TRANSFORMS[name](problem)
        return attempt.gain if by == "count" else measured_gain(attempt)

    for problem in problems:
        best, _ = learned.solve(problem, budget, by=by)
        shuffled = picker.sample(names, len(names))[:budget]
        rows.append(dict(learned=bool(best), random=any(gain(m, problem) > 0 for m in shuffled),
                         fixed=any(gain(m, problem) > 0 for m in names[:budget])))
    wins = sum(r["learned"] and not r["random"] for r in rows)
    losses = sum(r["random"] and not r["learned"] for r in rows)
    tail = sum(math.comb(wins + losses, k) for k in range(wins, wins + losses + 1)) / 2 ** (wins + losses)
    return dict(problems=n, budget=budget, **{k: sum(r[k] for r in rows) for k in ("learned", "random", "fixed")},
                learned_last_half=sum(r["learned"] for r in rows[n // 2:]), wins=wins, losses=losses,
                p_learned_better_than_random=tail)


def transfer_experiment(seed=0, train=12, test=20):
    """Learn on one field only, then get a single attempt per problem in that field and in two others.

    Nothing is learned during the test, so the two other fields measure transfer alone. A selector
    that keys its experience on the field knows nothing about a new one and guesses."""
    out = {}
    for kind in ("evolve", "power"):
        home, *others = FIELDS[kind]
        rng = np.random.default_rng(seed)
        by_shape, by_domain = Selector("shape", seed), Selector("domain", seed)
        for _ in range(train):
            problem = make(home, kind, rng)
            by_shape.solve(problem)
            by_domain.solve(problem)
        for domain in (home, *others):
            cases = [make(domain, kind, rng) for _ in range(test)]
            out[f"{kind}/{domain}"] = dict(
                by_shape=sum(bool(by_shape.solve(p, 1, learn=False)[0]) for p in cases),
                by_domain=sum(bool(by_domain.solve(p, 1, learn=False)[0]) for p in cases),
                untaught=sum(bool(Selector(seed=seed + i).solve(p, 1, learn=False)[0]) for i, p in enumerate(cases)),
                of=test)
    return out
