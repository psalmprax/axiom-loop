"""A small non-parametric model trained on the loop's verified examples.

Only (prompt, answer) crosses the training boundary. A query sees the same
prompt as NeoX. Retrieved answers and their edits are proposals, never verdicts.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np

from . import vocab

FILE = "memory.json"
# Modelled microseconds. The full scan scales with rows, the prefix table
# with the neighbourhood size. Sorting is bounded by the snapshot cap.
BASE = 125
PER_ROW = 0.18
PER_NEIGHBOR = 8
PER_PROPOSAL = 3
CALL = 8
CAP = 4096


def save(path: Path, pool, batch, genes):
    rows = {}
    for domain, examples in pool.items():
        data = [*examples.values(), *batch.get(domain, [])]
        # Preserve search examples in preference to synthetic practice.
        data.sort(key=lambda e: e.get("src", "dream") != "dream")
        rows[domain] = [[e["prompt"], e["answer"]] for e in data[-CAP:]]
    path.mkdir(parents=True, exist_ok=True)
    (path / FILE).write_text(json.dumps({"version": 1, "rows": rows,
                                        "neighbors": genes["neighbors"], "shortlist": genes["shortlist"]},
                                       separators=(",", ":"), sort_keys=True))
    return {d: len(v) for d, v in rows.items()}


def _features(domain, text):
    if domain == "mag":
        # The scale-free log-ratios are already quantized to tenths.
        return [round(10 * float(x)) for x in text.split(",")]
    return [ord(c) for c in text]


def _edits(answers, grammar, bag, limit):
    """Try unique neighbours first, then single substitutions preserving tree shape."""
    out = dict.fromkeys(answers)
    if len(out) < limit:
        order = sorted(range(len(bag)), key=lambda t: -bag[t])
        for token in order:
            for a in answers[:4]:
                for i, old in enumerate(a):
                    if old != token and grammar.arity[old] == grammar.arity[token]:
                        out[a[:i] + (token,) + a[i+1:]] = None
                        if len(out) == limit:
                            return tuple(out)
    return tuple(out)[:limit]


class Guide:
    call_ticks = CALL

    def __init__(self, examples, grammar, limit):
        n = len(grammar.ids)
        bag = np.full(n, 0.01)
        self.prefix = {}
        answers = []
        for answer, weight in examples:
            answers.append(answer)
            for i, token in enumerate(answer):
                prefix = answer[:i]
                if prefix not in self.prefix:
                    self.prefix[prefix] = np.zeros(n)
                self.prefix[prefix][token] += weight
                bag[token] += weight
        self.bag = bag / bag.sum()
        self.shortlist = _edits(answers, grammar, bag, limit)

    def distribution(self, prefix):
        counts = self.prefix.get(prefix)
        if counts is None:
            return self.bag
        # Smooth sparse continuations with the whole neighbourhood.
        return (counts + 0.25 * self.bag) / (counts.sum() + 0.25)


class Scorer:
    is_model = True
    name = "memory"

    def __init__(self, path: Path, domains, uid):
        data = json.loads((path / FILE).read_text())
        self.uid = uid
        self.neighbors, self.limit = data["neighbors"], data["shortlist"]
        if data["version"] != 1 or not 1 <= self.neighbors <= 128 or not 0 <= self.limit <= 256:
            raise ValueError("unsupported memory snapshot")
        self.index = {}
        self.domains = domains
        for d, mod in domains.items():
            features, answers = [], []
            for text, tokens in data["rows"][d]:
                a = mod.to_local(tokens)
                g = mod.GRAMMAR
                slots = 1
                for t in a:
                    if not slots:
                        raise ValueError("trailing answer tokens")
                    slots += g.arity[t] - 1
                if slots or len(a) > g.max_nodes:
                    raise ValueError("invalid answer")
                answers.append(a)
                features.append(_features(d, text))
            self.index[d] = np.asarray(features, dtype=np.int32), answers
        self.rules = {}
        for text, tokens in data["rows"]["self"]:
            for i, t in enumerate(tokens):
                self.rules.setdefault((text, tuple(tokens[:i])), Counter())[t] += 1

    def setup_ticks(self, domain):
        n = len(self.index[domain][1])
        return BASE + PER_ROW * n + PER_NEIGHBOR * min(self.neighbors, n) + PER_PROPOSAL * self.limit

    def prepare(self, prompt, grammar):
        d = next(k for k in self.domains if vocab.DOMAIN[k] == prompt[1])
        if grammar != self.domains[d].GRAMMAR:
            raise ValueError("unexpected grammar")
        features, answers = self.index[d]
        if not answers:
            return Guide([], grammar, 0)
        query = _features(d, "".join(vocab.TOKENS[t] for t in prompt[2:-1]))
        if d == "nnps":
            distances = np.count_nonzero(features != query, axis=1)
        else:
            distances = np.abs(features - query).sum(axis=1) / 10
        idx = np.argsort(distances, kind="stable")[:self.neighbors]
        weights = np.exp(-1.5 * (distances[idx] - distances[idx[0]]))
        return Guide([(answers[i], float(w)) for i, w in zip(idx, weights)], grammar, self.limit)

    def dist(self, ids, allowed):
        """Unbudgeted proposal generation and development fingerprints."""
        sep = ids.index(vocab.SEP)
        prefix = tuple(ids[sep+1:])
        if ids[1] == vocab.DOMAIN["self"]:
            text = "".join(vocab.TOKENS[t] for t in ids[2:sep])
            counts = self.rules.get((text, prefix), {})
            p = np.array([counts.get(t, 0) + 0.05 for t in allowed])
        else:
            d = next(k for k in self.domains if vocab.DOMAIN[k] == ids[1])
            grammar = self.domains[d].GRAMMAR
            guide = self.prepare(ids[:sep+1], grammar)
            probs = guide.distribution(tuple(grammar.ids.index(t) for t in prefix))
            p = probs[[grammar.ids.index(t) for t in allowed]]
        return p / p.sum()

    def close(self):
        pass
