"""Consolidated episodes, failure statistics and small trainable position networks."""
from collections import Counter, defaultdict
from itertools import product

import numpy as np

from .. import memory, rsi
from ..domains import nnps
from .symbolic import mine, simplify


class Archive:
    """Immutable anchor counts plus a decaying, bounded working tier."""
    def __init__(self, snapshot, capacity=512):
        self.capacity = capacity
        self.anchor = {d: Counter((p, m.to_local(a)) for p, a in snapshot["rows"][d])
                       for d, m in rsi.DOMAINS.items()}
        self.recent = {d: Counter() for d in self.anchor}
        self.misses = {d: Counter() for d in self.anchor}
        self.repairs = {d: Counter() for d in self.anchor}
        self.routes = Counter()
        self.evictions = 0

    def record(self, domain, prompt, answer, failures, route):
        """Learn soft negatives only: two tasks can share a lossy fingerprint."""
        if answer:
            self.recent[domain][prompt, answer] += 1
        for rejected in failures[:6]:
            self.misses[domain][prompt, rejected] += 1
            if answer:
                self.repairs[domain][rejected, answer] += 1
        if route:
            self.routes[domain, prompt, route] += 1

    def consolidate(self):
        for tier in (self.recent, self.misses, self.repairs):
            for d, counter in tier.items():
                kept = Counter({k: v*0.92 for k, v in counter.most_common(self.capacity) if v >= 0.1})
                self.evictions += len(counter)-len(kept)
                tier[d] = kept
        self.routes = Counter(dict(self.routes.most_common(1024)))

    def export(self):
        return {k: {d: [[x, y, v] for (x, y), v in rows.items()]
                    for d, rows in getattr(self, k).items()} for k in ("recent", "misses", "repairs")} | {
            "routes": [[*k, v] for k, v in self.routes.items()], "evictions": self.evictions}

    @classmethod
    def restore(cls, snapshot, data):
        archive = cls(snapshot)
        for k in ("recent", "misses", "repairs"):
            for d, rows in data[k].items():
                getattr(archive, k)[d] = Counter({(tuple(x) if k == "repairs" else x, tuple(y)): v
                                                  for x, y, v in rows})
        archive.routes = Counter({(d, p, source): n for d, p, source, n in data["routes"]})
        archive.evictions = data["evictions"]
        return archive


class Index:
    def __init__(self, archive, domain):
        self.domain = domain
        rows = archive.anchor[domain] + archive.recent[domain]
        self.exact = defaultdict(list)
        self.repair = defaultdict(list)
        self.negatives = archive.misses[domain]
        for (p, a), n in rows.most_common():
            self.exact[p].append((a, n))
        for (bad, good), _ in archive.repairs[domain].most_common():
            self.repair[bad].append(good)
        self.prompts = list(self.exact)
        self.x = np.asarray([memory._features(domain, p) for p in self.prompts])
        self.macros = mine(domain, (a for (_, a), count in rows.items()
                                    for _ in range(max(1, min(32, round(count))))))
        self.answers = list(dict.fromkeys(a for _, a in rows))

    def nearest(self, prompt, failures):
        if not self.prompts:
            return []
        delta = self.x - memory._features(self.domain, prompt)
        dist = (np.count_nonzero(delta, axis=1) if self.domain == "nnps"
                else np.abs(delta).sum(axis=1))
        choices = {}
        for i in np.argsort(dist, kind="stable")[:24]:
            for a, count in self.exact[self.prompts[i]][:12]:
                penalty = self.negatives[prompt, a] if failures else 0
                rank = (1+dist[i])*(1+penalty)/(1+count**0.5)
                choices[a] = min(choices.get(a, float("inf")), rank)
        return sorted(choices, key=choices.get)[:96]


def encode(prompts):
    digits = np.frombuffer("".join(prompts).encode("ascii"), dtype=np.uint8).reshape(-1, 15) - 48
    return np.eye(5, dtype=np.float32)[digits].reshape(-1, 75)


class Network:
    """One hidden layer predicts the token at each of five program positions."""
    def __init__(self, width, rng):
        self.w = rng.normal(0, .15, (75, width)).astype("f")
        self.v = rng.normal(0, .05, (width, 125)).astype("f")

    def fit(self, examples, rng, steps):
        eligible = [(p, a) for p, a in examples if len(a) <= 6]
        if not eligible:
            return
        x = encode([p for p, _ in eligible])
        targets = np.asarray([(a + (nnps.END,)*5)[:5] for _, a in eligible])
        for _ in range(steps):
            i = rng.integers(len(x), size=64)
            h = np.tanh(x[i] @ self.w)
            z = (h @ self.v).reshape(-1, 5, 25)
            prob = np.exp(z-z.max(axis=2, keepdims=True))
            prob /= prob.sum(axis=2, keepdims=True)
            prob[np.arange(len(i))[:, None], np.arange(5), targets[i]] -= 1
            grad = prob.reshape(-1, 125) * (.09/len(i))
            self.w -= x[i].T @ ((grad @ self.v.T) * (1-h*h))
            self.v -= h.T @ grad

    def logits(self, prompt):
        return (np.tanh(encode([prompt]) @ self.w) @ self.v).reshape(5, 25)

    def loss(self, rows):
        if not rows:
            return 0.
        targets = np.asarray([(a + (nnps.END,)*5)[:5] for _, a in rows])
        z = (np.tanh(encode([p for p, _ in rows]) @ self.w) @ self.v).reshape(-1, 5, 25)
        return float((np.logaddexp.reduce(z, axis=2) -
                      z[np.arange(len(rows))[:, None], np.arange(5), targets]).mean())


class Bank:
    """Synthesize programs from frequent fragments, then score many at once."""
    def __init__(self, index):
        singles = [(t,) for t in range(nnps.END)]
        short = singles + list(product(range(nnps.END), repeat=2))
        programs = dict.fromkeys(a[:-1] for a in index.answers if len(a) <= 6)
        for a in short:
            programs[a] = None
        for left, right in product(index.macros, index.macros + singles):
            for seq in (left+right, right+left):
                if len(seq) <= 5:
                    programs[simplify(seq)] = None
        # Discover paired wrappers from data, never from the task generator.
        wrappers = Counter((a[0], a[-2]) for a in index.answers if len(a) >= 4)
        for (left, right), _ in wrappers.most_common(12):
            for mid in index.macros + singles:
                programs[simplify((left, *mid, right))] = None
        # Learn which multi-token routines merit an additional free argument.
        for pair in index.macros[:10]:
            for a, b in product(singles, repeat=2):
                for candidate in (pair+a+b, a+pair+b, a+b+pair):
                    if len(candidate) <= 5:
                        programs[simplify(candidate)] = None
        for a, b in product(index.macros[:12], repeat=2):
            for x in singles:
                for candidate in (a+b+x, a+x+b, x+a+b):
                    if len(candidate) <= 5:
                        programs[simplify(candidate)] = None
        for triple in product(range(nnps.END), repeat=3):
            programs[triple] = None
        programs.pop((), None)
        self.answers = [p+(nnps.END,) for p in programs]
        self.tokens = np.asarray([(p+(nnps.END,)*5)[:5] for p in programs], dtype=np.int32).T.copy()
        self.offset = np.asarray([-.35 * len(a) for a in self.answers], dtype="f")

    def rank(self, net, prompt, size=2400):
        scores = self.offset.copy()
        for z, tokens in zip(net.logits(prompt), self.tokens):
            scores += z[tokens]
        # Pick an exact top-k and break score ties in insertion order.
        if len(scores) > size:
            cutoff = np.partition(scores, len(scores)-size)[-size]
            better = np.flatnonzero(scores > cutoff)
            subset = np.r_[better, np.flatnonzero(scores == cutoff)[:size-len(better)]]
        else:
            subset = np.arange(len(scores))
        for i in subset[np.argsort(-scores[subset], kind="stable")]:
            yield self.answers[i]
