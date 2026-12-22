"""Certificates: no change is adopted without one, and all of them share one error budget.

This is the Statistical Goedel Machine recipe (Wu et al., 2025, arXiv:2510.10232): replace the
proof a Goedel machine would need by a statistical test, and split a global error budget over
every test the run will ever make.

``MeanE`` is an anytime-valid test of "the candidate's mean compute cost per task is lower than the
baseline's" on paired fresh tasks (an unsolved task costs the whole budget, so solving more and
solving faster both count, in proportion to the compute they save). Each pair gives a saving
d in [-1, 1] (in task budgets); the test bets a fixed fraction lambda on it, e *= 1 + lambda d.
Under the null (expected saving <= 0, given the past) that product is a non-negative
supermartingale that starts at 1, so by Ville's inequality the chance that it ever reaches
1/alpha is at most alpha, however long we keep sampling and whenever we stop. Three lambdas are
mixed equally. ``SignE`` is the same idea for "wins more often than it loses"; the first version
of this loop used it, and it turned out to punish a model for a few milliseconds of overhead on
easy tasks as hard as it rewards solving a task nothing else solves.

``AlphaSpender`` gives the k-th test of a run the level alpha / (k (k + 1)). These sum to alpha,
so the chance that a run ever certifies a change that is not an improvement is at most alpha,
however many changes it tries.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Iterable

ALTERNATIVES = (0.6, 0.75, 0.9)      # win rates the test bets on, mixed equally


class AlphaSpender:
    def __init__(self, alpha: float = 0.05, used: int = 0):
        if not 0 < alpha < 1 or type(used) is not int or used < 0:
            raise ValueError("invalid error budget or attempt count")
        self.alpha, self.used = alpha, used

    def next(self) -> tuple[int, float]:
        self.used += 1
        k = self.used
        return k, self.alpha / (k * (k + 1))


@dataclass
class SignE:
    wins: int = 0
    losses: int = 0
    ties: int = 0

    def add(self, cand_costs: Iterable[float], base_costs: Iterable[float]) -> None:
        for c, b in zip(cand_costs, base_costs, strict=True):
            if not math.isfinite(c) or not math.isfinite(b):
                raise ValueError("nonfinite cost")
            if c < b:
                self.wins += 1
            elif c > b:
                self.losses += 1
            else:
                self.ties += 1

    @property
    def log_e(self) -> float:
        logs = [self.wins * math.log(2 * p) + self.losses * math.log(2 - 2 * p) for p in ALTERNATIVES]
        top = max(logs)
        return top + math.log(sum(math.exp(x - top) for x in logs) / len(logs))

    @property
    def reversed(self) -> "SignE":
        return SignE(self.losses, self.wins, self.ties)


LAMBDAS = (0.2, 0.5, 0.8)            # fractions the mean-cost test bets, mixed equally


def _mix(logs) -> float:
    top = max(logs)
    return top + math.log(sum(math.exp(x - top) for x in logs) / len(logs))


@dataclass
class MeanE:
    """Evidence that the candidate saves compute on average (and, kept alongside, that it wastes it)."""
    n: int = 0
    saved: float = 0.0               # total saving, in task budgets
    wins: int = 0
    losses: int = 0
    ties: int = 0
    better: list = field(default_factory=lambda: [0.0] * len(LAMBDAS))
    worse: list = field(default_factory=lambda: [0.0] * len(LAMBDAS))

    def add(self, cand_costs: Iterable[float], base_costs: Iterable[float], scale: float) -> None:
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError("invalid scale")
        for c, b in zip(cand_costs, base_costs, strict=True):
            if not math.isfinite(c) or not math.isfinite(b):
                raise ValueError("nonfinite cost")
            d = max(-1.0, min(1.0, (b - c) / scale))
            self.n += 1
            self.saved += d
            self.wins += c < b
            self.losses += c > b
            self.ties += c == b
            for i, lam in enumerate(LAMBDAS):
                self.better[i] += math.log1p(lam * d)
                self.worse[i] += math.log1p(-lam * d)

    def merge(self, other: "MeanE") -> "MeanE":
        return MeanE(self.n + other.n, self.saved + other.saved, self.wins + other.wins, self.losses + other.losses,
                     self.ties + other.ties, [a + b for a, b in zip(self.better, other.better)],
                     [a + b for a, b in zip(self.worse, other.worse)])

    @property
    def log_e(self) -> float:
        return _mix(self.better)

    @property
    def log_e_worse(self) -> float:
        return _mix(self.worse)


VETO_LOG_E = math.log(20)        # a project counts as significantly worse at this evidence
FUTILE_LOG_E = math.log(1 / 20)


@dataclass
class Test:
    """One certificate attempt: candidate system vs baseline system, pooled over projects."""
    name: str
    cand: str
    base: str
    k: int
    alpha: float
    by_domain: dict[str, MeanE] = field(default_factory=dict)
    status: str = "open"          # open, certified, vetoed, futile, exhausted

    @property
    def pooled(self) -> MeanE:
        out = MeanE()
        for e in self.by_domain.values():
            out = out.merge(e)
        return out

    def add(self, domain: str, cand_costs, base_costs, scale: float) -> None:
        self.by_domain.setdefault(domain, MeanE()).add(cand_costs, base_costs, scale)

    def decide(self, last: bool = False) -> str:
        if self.status != "open":
            return self.status
        pooled = self.pooled
        if any(e.log_e_worse >= VETO_LOG_E for e in self.by_domain.values()):
            self.status = "vetoed"
        elif pooled.log_e >= math.log(1 / self.alpha):
            self.status = "certified"
        elif (pooled.n >= 40 and pooled.log_e <= FUTILE_LOG_E) or (pooled.n >= 80 and pooled.saved <= 0) or \
                (pooled.n >= 240 and pooled.log_e < math.log(1 / self.alpha) / 3):
            self.status = "futile"            # stopping early never weakens the guarantee
        elif last:
            self.status = "exhausted"
        return self.status

    def record(self) -> dict[str, Any]:
        p = self.pooled
        return {"test": self.name, "candidate": self.cand, "baseline": self.base, "k": self.k, "alpha": self.alpha,
                "needed_log_e": math.log(1 / self.alpha), "log_e": p.log_e, "pairs": p.n, "saved": p.saved,
                "wins": p.wins, "losses": p.losses, "ties": p.ties, "status": self.status,
                "by_domain": {d: {"pairs": e.n, "saved": e.saved, "wins": e.wins, "losses": e.losses,
                                  "log_e_worse": e.log_e_worse} for d, e in self.by_domain.items()}}
