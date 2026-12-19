"""A scorer that does not recompute the part of a query the engine still holds.

`model.Scorer` starts the native engine from scratch for every query. Queries within a
search share the task's prompt, and often most of the partial answer, with the query
before them. `ReusingScorer` remembers which tokens the engine holds, returns to the
longest shared prefix and runs only the rest. It is a drop-in replacement: the same
interface, the same numbers and the same count of forward calls, so a search makes the
same decisions and is charged the same ticks. Only the stopwatch changes.

"The same numbers" is a property of the engine build, not a law, so it is checked rather
than assumed. On construction the scorer compares continued and fresh runs on its own
model, over the row counts that take the engine's different code paths, and reuses nothing
unless every comparison is bit-identical. With `check=True` it also compares every answer
it gives with a fresh run. Returning to a position inside the held tokens needs an engine
with a rewind call; without one the scorer can only continue or start over.
"""
import time

import numpy as np

from .. import engine, model as M

PROBE_PROMPTS = (5, 18, 40, 70)
PROBE_SUFFIXES = (1, 2, 3, 4, 6)

PlainScorer = M.Scorer          # starts the engine over for every query


class ReusingScorer(M.Scorer):
    """Next-token distributions identical to model.Scorer's, computed from the cached prefix."""

    def __init__(self, model, *, uid: str = "model", bits: int = 32, threads: int = 1, capacity: int = 256,
                 rewind: bool | None = None, check: bool = False):
        super().__init__(model, uid=uid, bits=bits, threads=threads, capacity=capacity)
        available = bool(getattr(self.engine, "supports_rewind", lambda: False)())
        if rewind and not available:
            self.close()
            raise ValueError("this native library cannot rewind")
        self.rewind = available if rewind is None else bool(rewind)
        self.check = check
        self.capacity = capacity
        self.held: tuple[int, ...] = ()            # the tokens the engine holds now
        self.tokens_asked = self.tokens_run = 0
        self.reuse = True
        self.reuse = self._exact(model.config.vocab_size)
        self.tokens_asked = self.tokens_run = 0

    def _fresh(self, key):
        self.engine.reset()
        self.held = ()
        out = self.engine.run(np.asarray(key, np.int64), last_only=True)[0]
        self.held = key
        self.tokens_run += len(key)
        return out

    def _run(self, key):
        """Logits after the last token of `key`, running as few tokens as the engine allows."""
        held = self.held
        shared = 0
        for a, b in zip(key, held):
            if a != b:
                break
            shared += 1
        start = min(shared, len(key) - 1)          # the last token is always run: its logits are the answer
        if not self.reuse or start == 0 or (start < len(held) and not self.rewind):
            return self._fresh(key)
        try:
            if start < len(held):
                self.engine.rewind(start)
            self.held = held[:start]
            out = self.engine.run(np.asarray(key[start:], np.int64), last_only=True)[0]
        except Exception:
            self.engine.reset()                    # never leave the record of what is held out of step
            self.held = ()
            raise
        self.held = key
        self.tokens_run += len(key) - start
        return out

    def logits(self, ids):
        key = tuple(ids)
        hit = self.cache.get(key)
        if hit is None:
            self.tokens_asked += len(key)
            hit = self._run(key)
            if self.check and self.reuse:
                run = self.tokens_run
                if not np.array_equal(hit, self._fresh(key)):
                    raise AssertionError("reusing the cached prefix changed the logits")
                self.tokens_run = run              # the comparison is not part of the work
            self.forwards += 1
            if len(self.cache) > 200_000:
                self.cache.clear()
            self.cache[key] = hit
        return hit

    def _exact(self, vocabulary: int) -> bool:
        """Does continuing from a cached prefix give bit-identical logits on this model and build?

        Prompts on both sides of the engine's 64-row block, and suffixes on both sides of its
        switch between the single-row and the batched path, are compared with fresh runs."""
        rng = np.random.default_rng(20261219)
        try:
            for prompt_length in PROBE_PROMPTS:
                if prompt_length + max(PROBE_SUFFIXES) + 2 > self.capacity:
                    continue
                prompt = tuple(int(t) for t in rng.integers(0, vocabulary, prompt_length))
                for suffix_length in PROBE_SUFFIXES:
                    wanted = prompt + tuple(int(t) for t in rng.integers(0, vocabulary, suffix_length))
                    detour = prompt + tuple(int(t) for t in rng.integers(0, vocabulary, suffix_length + 1))
                    fresh = self._fresh(wanted).copy()
                    self._fresh(prompt)
                    if not np.array_equal(self._run(wanted), fresh):          # continue
                        return False
                    if self.rewind:
                        self._fresh(detour)
                        if not np.array_equal(self._run(wanted), fresh):      # rewind, then continue
                            return False
                        if not np.array_equal(self._run(wanted), fresh):      # the same query once more
                            return False
            return True
        finally:
            self.engine.reset()
            self.held = ()

    def forget(self) -> None:
        """Start the next query from scratch, as a scorer that has just been created would."""
        self.engine.reset()
        self.held = ()

    def saved(self) -> float:
        """Share of the tokens asked for that did not have to be run."""
        return 1 - self.tokens_run / self.tokens_asked if self.tokens_asked else 0.0


def compare(model, tasks, rule_sets, budgets, *, rounds: int = 3, rewind: bool | None = None, check: bool = False):
    """The loop's own search with the plain scorer and with the reusing one, on the same tasks.

    `tasks` maps a domain to (its module, a list of tasks), `rule_sets` a name to
    {domain: (priority, consult)} and `budgets` a domain to ticks. Every search starts cold,
    with an empty cache and a fresh context, and is run `rounds` times with each scorer in
    alternating order; the best time of each is kept. The two results must be equal in every
    field, and the function raises if they are not. Returns, per rule set, the seconds for
    each scorer, their ratio and the share of model tokens that did not have to be run."""
    plain = PlainScorer(model, uid="plain")
    reusing = ReusingScorer(model, uid="reusing", rewind=rewind, check=check)
    scorers = (("plain", plain), ("reusing", reusing))
    out = {"reuse": reusing.reuse, "rewind": reusing.rewind, "rules": {}}
    try:
        for name, by_domain in rule_sets.items():
            seconds = {"plain": 0.0, "reusing": 0.0}
            count = solved = calls = 0
            reusing.tokens_asked = reusing.tokens_run = 0
            for domain, (module, items) in tasks.items():
                priority, consult = by_domain[domain]
                for index, task in enumerate(items):
                    best, results = {}, {}
                    for round_ in range(rounds):
                        for label, scorer in scorers[::1 if (index + round_) % 2 == 0 else -1]:
                            scorer.cache.clear()
                            reusing.forget()             # every search pays for its own prompt
                            context = module.context(task)
                            start = time.perf_counter()
                            results[label] = engine.search(context, scorer, priority, consult, budgets[domain])
                            elapsed = time.perf_counter() - start
                            best[label] = min(best.get(label, elapsed), elapsed)
                    if results["plain"] != results["reusing"]:
                        raise AssertionError(f"the two scorers disagree on {domain} task {index} under {name}")
                    for label in seconds:
                        seconds[label] += best[label]
                    count += 1
                    solved += results["plain"].solved
                    calls += results["plain"].forwards
            out["rules"][name] = dict(tasks=count, solved=solved, model_calls=calls,
                                      plain_seconds=seconds["plain"], reusing_seconds=seconds["reusing"],
                                      speed=seconds["plain"] / seconds["reusing"] if seconds["reusing"] else None,
                                      tokens_saved=reusing.saved())
    finally:
        plain.close()
        reusing.close()
    return out
