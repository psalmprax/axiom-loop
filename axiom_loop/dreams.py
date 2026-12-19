"""Self-made practice tasks.

The loop keeps a simple model of what its own verified answers look like (token frequencies),
samples new answers from it, optionally makes them one step harder, and turns each into a task
with the project's own executor. The answer is checked by the project's judge like any other, so
every training example is still judge-verified; none of them reads a task's hidden answer.
(DreamCoder calls these fantasies; the 'one step harder' part is what gives training signal
beyond what search can already solve.)
"""
from __future__ import annotations

import random
from typing import Iterable

import numpy as np

from .engine import Grammar


class Prior:
    def __init__(self, grammar: Grammar):
        self.grammar = grammar
        self.counts = np.ones(len(grammar.ids))

    def fit(self, answers: Iterable[tuple[int, ...]]) -> "Prior":
        self.counts = np.ones(len(self.grammar.ids))
        for a in answers:
            for t in a:
                self.counts[t] += 1
        return self

    def sample(self, rng: random.Random) -> tuple[int, ...]:
        g = self.grammar
        ar = g.arity
        prefix: list[int] = []
        open_ = 1
        while open_:
            slack = g.max_nodes - len(prefix) - open_
            legal = [t for t in range(len(ar)) if ar[t] <= slack]
            t = rng.choices(legal, weights=[self.counts[x] for x in legal])[0]
            prefix.append(t)
            open_ += ar[t] - 1
        return tuple(prefix)


def stretch(answer: tuple[int, ...], grammar: Grammar, rng: random.Random) -> tuple[int, ...]:
    """One step harder: one more primitive in a chain, or one leaf grown into an operation in a tree."""
    ar = grammar.arity
    if len(answer) + (1 if 1 in ar else 2) > grammar.max_nodes:
        return answer
    if 1 in ar:                                   # chain closed by an end token
        ops = [t for t in range(len(ar)) if ar[t] == 1]
        at = rng.randrange(len(answer))           # anywhere before the end token
        return (*answer[:at], rng.choice(ops), *answer[at:])
    leaves = [i for i, t in enumerate(answer) if ar[t] == 0]
    ops = [t for t in range(len(ar)) if ar[t] == 2]
    all_leaves = [t for t in range(len(ar)) if ar[t] == 0]
    at = rng.choice(leaves)
    grown = (rng.choice(ops), answer[at], rng.choice(all_leaves))
    if rng.random() < 0.5:
        grown = (grown[0], grown[2], grown[1])
    return (*answer[:at], *grown, *answer[at + 1:])


def make(module, prior: Prior, n: int, stretch_p: float, rng: random.Random, used: set[str],
         have: set[str] | frozenset = frozenset()) -> list[dict]:
    """Up to n new judge-verified practice examples: {key, prompt, answer (vocabulary ids), stretched}.

    ``have`` holds the keys already in the training pool (no point practising those again). Every key
    made here is added to ``used``, so no later test can be drawn from a task the model practised on.
    A practice task may repeat a task from an earlier, already decided test."""
    out = []
    mine: set[str] = set()
    for _ in range(20 * n):
        if len(out) >= n:
            break
        answer = prior.sample(rng)
        stretched = rng.random() < stretch_p
        if stretched:
            answer = stretch(answer, module.GRAMMAR, rng)
        task = module.dream(answer, rng)
        if task is None:
            continue
        key = module.novel_key(task)
        if key in have or key in mine:
            continue
        if not module.context(task).verify(answer):      # the project's judge has the last word
            continue
        mine.add(key)
        used.add(key)
        out.append({"key": key, "prompt": module.prompt_text(task), "answer": module.to_answer(answer),
                    "stretched": stretched})
    return out
