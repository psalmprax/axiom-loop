"""The three projects behind one interface: tasks, prompt, solve, recheck, render."""
from __future__ import annotations

from dataclasses import dataclass, field
from types import ModuleType
from typing import Any

from . import apedp, maggrav, nnps


@dataclass
class Domain:
    module: ModuleType
    budget: int                 # candidates per task (nnps, mag); proposals per task (apedp)
    n_train: int                # fresh training tasks per iteration
    n_holdout: int
    explore: int = 0            # apedp: random proposals added while collecting training data
    options: dict[str, Any] = field(default_factory=dict)

    @property
    def name(self) -> str:
        return self.module.NAME

    def solve(self, scorer, task, *, collecting: bool = False, seed: int = 0) -> dict:
        m = self.module
        if m is apedp:
            return m.solve(scorer, task, k=self.budget, explore=self.explore if collecting else 0, seed=seed)
        return m.solve(scorer, task, self.budget)


def default(scale: str = "small") -> list[Domain]:
    if scale == "tiny":   # unit tests
        return [Domain(nnps, 300, 12, 8), Domain(maggrav, 300, 12, 8), Domain(apedp, 4, 2, 2, explore=2)]
    return [Domain(nnps, 1000, 200, 60), Domain(maggrav, 800, 120, 50), Domain(apedp, 6, 40, 30, explore=6)]
