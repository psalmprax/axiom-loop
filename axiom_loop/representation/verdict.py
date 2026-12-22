"""What a check established, how strongly, and under which assumptions."""
from dataclasses import dataclass
from typing import Any

STRENGTH = {"refuted": 0, "examples": 1, "measured": 2, "bounded": 3, "proved": 4}


@dataclass(frozen=True)
class Verdict:
    """status is one of
    proved    exact: symbolic identity or exact rational arithmetic
    bounded   randomized test; `error` bounds the chance that a false claim passed
    measured  numerical; `error` is the measured residual, relative unless the scope says otherwise
    examples  agreement on a finite set of cases only
    refuted   a counterexample or a residual above tolerance; `witness` holds it
    """
    status: str
    scope: str
    error: float = 0.0
    witness: Any = None

    def __post_init__(self):
        if self.status not in STRENGTH:
            raise ValueError(f"unknown verdict: {self.status}")

    @property
    def ok(self) -> bool:
        return self.status != "refuted"

    def at_least(self, status: str) -> bool:
        return STRENGTH[self.status] >= STRENGTH[status]
