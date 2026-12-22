"""The parts of the loop the loop itself can never change.

Ledger, verifier pins, frozen holdouts and the promotion gate. The loop mutates
model weights and its training set only; everything that decides whether a
change is an improvement lives here or in the pinned project checkouts.
"""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence


def canonical(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode()


def digest(obj: Any) -> str:
    return hashlib.sha256(canonical(obj)).hexdigest()


def file_digest(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class IntegrityError(RuntimeError):
    """A pinned verifier, a frozen holdout or the ledger no longer matches its record."""


# ---------------------------------------------------------------------------
# Hash-chained ledger
# ---------------------------------------------------------------------------
class Ledger:
    """Append-only JSONL; every record commits to the hash of the one before it."""

    GENESIS = "0" * 64

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.head = self.verify() if self.path.exists() else self.GENESIS

    def append(self, kind: str, payload: dict[str, Any]) -> str:
        return self.append_many([(kind, payload)])

    def append_many(self, events, *, expected_head=None) -> str:
        """Serialize decisions and refuse to commit against a stale snapshot."""
        import fcntl
        with open(self.path, "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            last = next((line for line in reversed(f.read().splitlines()) if line.strip()), None)
            prev = json.loads(last)["hash"] if last else self.GENESIS
            if expected_head is not None and prev != expected_head:
                raise IntegrityError("ledger changed during review, refresh the decision")
            lines = []
            for kind, payload in events:
                body = {"kind": kind, "time": time.time(), "prev": prev, "payload": payload}
                prev = digest(body)
                lines.append(json.dumps({**body, "hash": prev}, sort_keys=True, default=str) + "\n")
            f.seek(0, 2)
            f.write("".join(lines))
            f.flush()
        self.head = prev
        return prev

    def records(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        import fcntl
        with self.path.open() as f:
            fcntl.flock(f, fcntl.LOCK_SH)
            return [json.loads(line) for line in f if line.strip()]

    def verify(self) -> str:
        prev = self.GENESIS
        for i, rec in enumerate(self.records()):
            body = {k: rec[k] for k in ("kind", "time", "prev", "payload") if k in rec}
            if rec.get("prev") != prev or digest(body) != rec.get("hash"):
                raise IntegrityError(f"ledger broken at record {i}")
            prev = rec["hash"]
        return prev


# ---------------------------------------------------------------------------
# Verifier pins
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class VerifierPin:
    """A project checkout the loop may import its judge from, fixed by commit and file hashes."""

    name: str
    root: str
    commit: str
    files: tuple[tuple[str, str], ...]  # (relative path, sha256)

    @staticmethod
    def head(root: str | Path) -> str:
        out = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True)
        if out.returncode:
            raise IntegrityError(f"{root} is not a git checkout")
        return out.stdout.strip()

    @staticmethod
    def dirty(root: str | Path, rel: Sequence[str]) -> list[str]:
        out = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", *rel],
                             capture_output=True, text=True)
        return [line for line in out.stdout.splitlines() if line.strip()]

    @classmethod
    def create(cls, name: str, root: str | Path, rel_files: Iterable[str]) -> "VerifierPin":
        root = Path(root).resolve()
        rel = sorted(set(rel_files))
        changed = cls.dirty(root, rel)
        if changed:
            raise IntegrityError(f"{name}: verifier files differ from the commit: {changed}")
        return cls(name, str(root), cls.head(root), tuple((r, file_digest(root / r)) for r in rel))

    def check(self) -> None:
        root = Path(self.root)
        if self.head(root) != self.commit:
            raise IntegrityError(f"{self.name}: checkout moved off pinned commit {self.commit[:12]}")
        for rel, want in self.files:
            if file_digest(root / rel) != want:
                raise IntegrityError(f"{self.name}: {rel} changed since it was pinned")

    def record(self) -> dict[str, Any]:
        return {"name": self.name, "root": self.root, "commit": self.commit, "files": dict(self.files)}


@dataclass(frozen=True)
class FilePin:
    """Hashes of the loop's own judging code, checked every iteration, so the gate cannot change mid-run."""

    name: str
    root: str
    files: tuple[tuple[str, str], ...]

    @classmethod
    def create(cls, name: str, root: str | Path, rel_files: Iterable[str]) -> "FilePin":
        root = Path(root).resolve()
        return cls(name, str(root), tuple((r, file_digest(root / r)) for r in sorted(set(rel_files))))

    def check(self) -> None:
        for rel, want in self.files:
            if file_digest(Path(self.root) / rel) != want:
                raise IntegrityError(f"{self.name}: {rel} changed during the run")

    def record(self) -> dict[str, Any]:
        return {"name": self.name, "root": self.root, "files": dict(self.files)}


# ---------------------------------------------------------------------------
# Frozen holdouts
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class FrozenHoldout:
    domain: str
    tasks: tuple[Any, ...]
    keys: frozenset[str]   # content hash of each task's visible part
    seal: str              # hash over all task contents

    @classmethod
    def freeze(cls, domain: str, tasks: Sequence[Any], key) -> "FrozenHoldout":
        keys = [key(t) for t in tasks]
        if len(set(keys)) != len(keys):
            raise IntegrityError(f"{domain}: duplicate holdout tasks")
        return cls(domain, tuple(tasks), frozenset(keys), digest([digest(t) for t in tasks]))

    def check(self) -> None:
        if digest([digest(t) for t in self.tasks]) != self.seal:
            raise IntegrityError(f"{self.domain}: holdout tasks changed after freezing")

    def assert_disjoint(self, keys: Iterable[str]) -> None:
        leaked = self.keys.intersection(keys)
        if leaked:
            raise IntegrityError(f"{self.domain}: {len(leaked)} training tasks are holdout tasks")


# ---------------------------------------------------------------------------
# Promotion gate
# ---------------------------------------------------------------------------
def binom_tail(k: int, n: int) -> float:
    """P[X >= k] for X ~ Binomial(n, 1/2), exact."""
    if n == 0:
        return 1.0
    return sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n


@dataclass(frozen=True)
class PairedResult:
    domain: str
    wins: int
    losses: int
    ties: int
    p_better: float   # one-sided sign test that the candidate is better
    p_worse: float    # one-sided sign test that the candidate is worse

    @classmethod
    def from_costs(cls, domain: str, incumbent: Sequence[float], candidate: Sequence[float]) -> "PairedResult":
        """Lower cost is better (e.g. candidates tried before a verified solution; unsolved = budget + 1)."""
        if len(incumbent) != len(candidate):
            raise ValueError("paired results need equal lengths")
        wins = sum(c < i for i, c in zip(incumbent, candidate))
        losses = sum(c > i for i, c in zip(incumbent, candidate))
        n = wins + losses
        return cls(domain, wins, losses, len(candidate) - n, binom_tail(wins, n), binom_tail(losses, n))


def gate(results: Sequence[PairedResult], alpha: float = 0.05) -> tuple[bool, str]:
    """Promote only if the pooled sign test says better and no domain is significantly worse."""
    for r in results:
        if r.p_worse <= alpha:
            return False, f"{r.domain} regressed (losses {r.losses} vs wins {r.wins}, p={r.p_worse:.4f})"
    wins = sum(r.wins for r in results)
    losses = sum(r.losses for r in results)
    p = binom_tail(wins, wins + losses)
    if wins > losses and p <= alpha:
        return True, f"pooled wins {wins} vs losses {losses}, p={p:.4f}"
    return False, f"not significant: pooled wins {wins} vs losses {losses}, p={p:.4f}"
