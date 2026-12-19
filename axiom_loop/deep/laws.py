"""Enumerate rational subtrees on the training grid and solve for missing siblings.

Floating-point keys are hints. Only exact interval checks accept an expression.
"""
from fractions import Fraction
from functools import lru_cache

import numpy as np
from scipy.spatial import cKDTree

from ..core import IntegrityError
from ..domains import maggrav as mag
from ..research import verify


def normalized(values):
    return np.log(values[..., 1:] / values[..., :1])


class Atlas:
    """Bottom-up catalogue, sharing subtrees that agree on all training coordinates."""
    def __init__(self, nodes=13):
        if nodes not in range(3, 14, 2):
            raise ValueError("use an odd size from 3 to 13")
        coords = np.array(mag.TRAIN_RS, dtype=float)
        self.values = np.array([np.ones(len(coords)), *coords.T])
        self.positive = np.array([True, True, False])
        self.links = np.array([(3, -1, -1), (4, -1, -1), (5, -1, -1)])
        self.size = np.ones(3, dtype=int)
        self.expanded = 0
        # Absolute scale affects admissibility under the bounded scale interval.
        seen = {(self.values[i].round(10).tobytes(), bool(self.positive[i])) for i in range(3)}
        for n in range(3, nodes+1, 2):
            batches = []
            for split in range(1, n-1, 2):
                x = np.flatnonzero(self.size == split)
                y = np.flatnonzero(self.size == n-1-split)
                left, right = np.repeat(x, len(y)), np.tile(y, len(x))
                for op, fn in enumerate((np.add, np.multiply, np.divide)):
                    mask = self.positive[right] if op == 2 else left <= right
                    a, b = left[mask], right[mask]
                    v = fn(self.values[a], self.values[b])
                    self.expanded += len(a)
                    positive = self.positive[a].copy()
                    if op == 0:
                        positive |= self.positive[b]
                    if op == 1:
                        positive &= self.positive[b]
                    keep = []
                    for i, row in enumerate(v.round(10)):
                        k = (row.tobytes(), bool(positive[i]))
                        if k not in seen:
                            seen.add(k)
                            keep.append(i)
                    if keep:
                        links = np.column_stack((np.full(len(keep), op), a[keep], b[keep]))
                        batches.append((v[keep], links, positive[keep]))
            rows, links, pos = zip(*batches)
            self.values = np.vstack((self.values, *rows))
            self.links = np.vstack((self.links, *links))
            self.positive = np.concatenate((self.positive, *pos))
            self.size = np.pad(self.size, (0, sum(map(len, rows))), constant_values=n)
        self.index = cKDTree(normalized(self.values))
        self.scales = np.unique(self.values[:, 2].round(12))

    def tokens(self, index):
        op, a, b = map(int, self.links[index])
        return (op,) if a == -1 else (op, *self.tokens(a), *self.tokens(b))

    def proposals(self, mids, limit):
        """Infer the missing factor, divisor, numerator or summand of a tree."""
        values = self.values
        hits = {}
        probes = 0

        def match(targets, combine):
            nonlocal probes
            probes += len(targets)
            # Recover multiple absolute scales for proportional training vectors.
            dist, found = self.index.query(normalized(targets), k=8, distance_upper_bound=1e-8)
            for i, j in zip(*np.where(np.isfinite(dist))):
                idx = found[i, j]
                a = combine(i, idx)
                if a and len(a) <= limit:
                    hits[a] = None

        match(mids[None, :], lambda _, j: self.tokens(j))
        small = np.flatnonzero(self.size <= 9)
        for op, flipped, residuals in (
            (1, False, mids/values[small]),
            (2, False, mids*values[small]),
            (2, True, values[small]/mids),
        ):
            def join(i, j):
                a, b = (small[i], j) if flipped else (j, small[i])
                if op == 2 and not self.positive[b]:
                    return None
                return op, *self.tokens(a), *self.tokens(b)
            match(residuals, join)
        # At r=s=1 the missing operand has one of the catalogue's known
        # values. This fixes the unknown overall scale for each sum.
        for start in range(0, len(small), 96):
            lhs = small[start:start+96]
            base = values[lhs]
            totals = base[:, 2, None] + self.scales[None, :]
            residuals = (mids/mids[2]) * totals[:, :, None] - base[:, None, :]
            i, j = np.where((residuals > 0).all(axis=2))

            def add(k, idx):
                if abs(values[idx, 2]-self.scales[j[k]]) <= 1e-9:
                    return 0, *self.tokens(lhs[i[k]]), *self.tokens(idx)
                return None
            match(residuals[i, j], add)
        if not hits and limit >= 23:
            # Broaden the missing-sibling search only after the cheap pass.
            # If u + v = c*y, projecting away y leaves opposite vectors.
            # This eliminates c and avoids enumerating every possible scale.
            big = np.flatnonzero(self.size > 9)
            residual = values - values[:, 2, None]*(mids/mids[2])
            projected = cKDTree(residual)
            probes += len(big)
            dist, found = projected.query(-residual[big], distance_upper_bound=1e-8)
            for k in np.flatnonzero(np.isfinite(dist)):
                a, b = big[k], found[k]
                if self.size[a]+self.size[b]+1 <= limit:
                    hits[0, *self.tokens(a), *self.tokens(b)] = None
            if not hits:
                for op, targets in ((1, mids/values[big]), (2, mids*values[big]),
                                    (3, values[big]/mids)):
                    def combine(i, j):
                        a, b = (big[i], j) if op == 3 else (j, big[i])
                        if op != 1 and not self.positive[b]:
                            return None
                        return min(op, 2), *self.tokens(a), *self.tokens(b)
                    match(targets, combine)
        return sorted(hits, key=lambda a: (len(a), a)), probes


@lru_cache(maxsize=1)
def catalogue():
    return Atlas()


def search(task, limit=31):
    if limit not in range(3, 32, 2):
        raise ValueError("expected an odd size from 3 through 31")
    if [(Fraction(r[2]), Fraction(r[3])) for r in task["train"]] != mag.TRAIN_RS:
        raise ValueError("unexpected training conditions")
    mids = np.array([float((Fraction(r[4])+Fraction(r[5]))/2) for r in task["train"]])
    if not np.all(np.isfinite(mids) & (mids > 0)):
        raise ValueError("nonpositive or invalid training midpoints")
    proposals, probes = catalogue().proposals(mids, limit)
    au = mag._au()
    rows = au.records([mag._dec(au, r) for r in task["train"]])
    for i, answer in enumerate(proposals, 1):
        tree = mag.to_tree(mag.to_answer(answer))
        au.validate(tree, limit)
        if mag.train_interval(au, tree, rows) is None:
            continue
        # Freeze the first exact training fit. Held-out rows cannot steer search.
        primary = verify.checker("mag", task, True)(answer)
        secondary = verify.replay("mag", task, answer)
        if primary != secondary:
            raise IntegrityError("rational replay disagreement")
        return answer if primary else None, probes, i
    return None, probes, len(proposals)
