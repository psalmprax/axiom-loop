"""Experimental, replayable search advice. Only campaign practice can write memory."""
from collections import Counter, defaultdict
from pathlib import Path
import random

import numpy as np

from ..core import IntegrityError, Ledger, digest, file_digest
from ..domains import nnps
from ..research import verify
from ..research.cohort import load
from ..synthesis.branch import route
from . import campaign, replay

MODES = ("plain", "lookup", "fast", "rehearsed")
REVIEW_ROUNDS = 10
WIDTH = 1024
ACTIVE = 24


def attempt(task, bank):
    """Stop at the first visible match. A match needs two independent executions."""
    for rank, program in enumerate(bank, 1):
        if nnps.verify(task, program):
            if not verify.replay("nnps", task, [*program, nnps.END]):
                raise IntegrityError("adviser replay disagreement")
            return program, rank
    return None, len(bank)


class Adviser:
    """One frozen tree, with separate readouts for programs and first moves.

    A fixed sparse hidden representation feeds an online delta-rule memory.
    The exact-feature control observes the same successes and rejections.
    """

    def __init__(self, tree):
        self.tree = tree
        programs = sorted({tuple(p) for _, leaf in campaign.nodes(tree) for p in leaf["try"]})
        self.index = {p: i + nnps.END for i, p in enumerate(programs)}
        self.exact = defaultdict(Counter)
        self.weights = np.zeros((nnps.END + len(programs), WIDTH), dtype=np.float32)
        dsl, _ = nnps._import()
        self.offset = np.cumsum([0, *dsl.FEAT_CARD[:-1]])
        rng = np.random.default_rng(413)
        self.projection = rng.standard_normal((sum(dsl.FEAT_CARD), WIDTH), dtype=np.float32)
        self.writes = self.rejects = self.hits = 0
        self.compiled = {}
        self.review = []
        self.review_count = 0
        self.rehearsed = None

    def _active(self, features):
        # Equivalent to a one-hot input layer followed by winner-take-all units.
        activation = self.projection[self.offset + features].sum(axis=0)
        return np.argpartition(activation, -ACTIVE)[-ACTIVE:]

    def _observe(self, task, source, remember=False):
        if self.rehearsed is not None:
            raise RuntimeError("adviser is frozen")
        f = tuple(task["feat"])
        bank = route(self.tree, f)
        found, cost = attempt(task, bank)
        # Each rejected candidate receives a zero target. Untested ones are unknown.
        slots = [self.index[tuple(p)] for p in bank[:cost]]
        expected = np.zeros(cost + nnps.END, dtype=np.float32)
        expected[source[0]] = 1
        if found:
            expected[-1] = 1
        outputs = [*range(nnps.END), *slots]
        # Each nonnegative key stores hits and its negative complement stores attempts.
        counts = self.exact[f]
        for i, value in zip(outputs, expected, strict=True):
            counts[i] += int(value)
            counts[~i] += 1
        active = self._active(f)
        self._write(self.weights, outputs, active, expected)
        if remember:
            self.review.append((outputs, active, expected))
        self.writes += 1
        self.hits += int(found is not None)
        self.rejects += cost - int(found is not None)

    @staticmethod
    def _write(weights, outputs, active, expected):
        # Normalized rank-one correction on just the addressed synapses.
        block = np.ix_(outputs, active)
        prior = weights[block]
        error = expected - prior.mean(axis=1)
        weights[block] = prior + .12 * error[:, None]

    def _scores(self, features, outputs, mode):
        if mode == "lookup":
            counts = self.exact.get(tuple(features), Counter())
            return np.array([counts[i] / (counts[~i] + 2) for i in outputs])
        if mode not in ("fast", "rehearsed"):
            raise ValueError("invalid adviser mode")
        weights = self.rehearsed if mode == "rehearsed" and self.rehearsed is not None else self.weights
        read = weights[np.ix_(outputs, self._active(features))].mean(axis=1)
        return np.clip(read, 0, 1)

    def freeze(self):
        # Precompute orders only for practice signatures. No test-time cache writes.
        if self.rehearsed is not None:
            raise RuntimeError("adviser is already frozen")
        self.weights.flags.writeable = False
        self.rehearsed = self.weights.copy()
        for event in self.review:
            self._write(self.rehearsed, *event)
        self.review_count = len(self.review)
        self.review.clear()
        self.rehearsed.flags.writeable = False
        self.compiled = {(mode, f): self.rank(f, mode)
                         for mode in MODES[1:] for f in self.exact}

    def rank(self, features, mode):
        if mode != "plain":
            cached = self.compiled.get((mode, tuple(features)))
            if cached is not None:
                return cached
        bank = route(self.tree, features)
        if mode == "plain" or not bank:
            return bank
        scores = self._scores(features, [self.index[tuple(p)] for p in bank], mode)
        # Preserve a preference for the campaign order under weak evidence.
        scores = scores + .15 / np.arange(1, len(bank)+1)
        return [bank[i] for i in np.argsort(-scores, kind="stable")]

    def first_moves(self, features, mode):
        if mode == "plain":
            return None
        scores = self._scores(features, range(nnps.END), mode)
        return np.argsort(-scores, kind="stable").tolist()

    def stats(self):
        return dict(episodes=self.writes, matches=self.hits, rejected=self.rejects,
                    signatures=len(self.exact), programs=len(self.index),
                    review_updates=self.review_count,
                    review_bytes=0 if self.rehearsed is None else self.rehearsed.nbytes,
                    fast_bytes=self.weights.nbytes + self.projection.nbytes)


def restore(folder, pin, write_rounds=None):
    """Reconstruct practice rows from seeds and check them against the ledger.

    Replaying the ledger avoids storing a second independently mutable model.
    No validation row, monitor, or test label is used for weight updates.
    """
    library = replay.validate_library(folder)
    receipt = load(folder / "result.json")
    config = receipt["config"]
    if config["project"] != pin.commit or config["version"] != file_digest(Path(campaign.__file__)):
        raise IntegrityError("incompatible campaign")
    if write_rounds is None:
        write_rounds = receipt["rounds"]
    if not 1 <= write_rounds <= receipt["rounds"]:
        raise ValueError("invalid practice prefix")
    model = Adviser(library["tree"])
    used = set()
    campaign.draw(config["seed"], 1000, used, split=True)
    records = Ledger(folder / "history.jsonl").records()
    for step, record in enumerate(records, 1):
        info = record["payload"]
        if info["config"] != config:
            raise IntegrityError("campaign settings changed")
        rng = random.Random(digest([config["seed"], step]))
        rng.random()  # campaign.run samples the curriculum level before each batch
        rows = campaign.draw(rng.getrandbits(64), config["batch"], used, info["level"], split=True)
        state = load(campaign.pointer(folder, step))
        keys = state["keys"]
        gates = keys[len(rows):]
        if (digest([(t["feat"], p) for t, p in rows]) != digest(state["new"])
                or keys[:len(rows)] != [nnps.key(t) for t, _ in rows]
                or len(set(gates)) != config["gate"] or len(gates) != config["gate"]
                or used.intersection(gates)):
            raise IntegrityError("practice replay failed")
        used.update(gates)
        if step <= write_rounds:
            for task, source in rows:
                model._observe(task, source, remember=step <= REVIEW_ROUNDS)
    model.freeze()
    pin.check()
    return model, library["ops"], used
