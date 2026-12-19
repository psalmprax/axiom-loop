"""non-neural-program-search: list-processing DSL tasks, judged by the project's own executor.

The model plugs into the project's own best-first ``search`` through the same
three-call proposer interface its baselines use, and sees the same 15 discrete
I/O features as the project's learned proposers.
"""
from __future__ import annotations

import os
import random
import sys

import numpy as np

from .. import vocab
from ..core import digest

ROOT = os.environ.get("AXIOM_LOOP_NNPS", "/home/claude/psalmprax/non-neural-program-search")
PIN_FILES = ["src/dsl.py", "src/proposers.py", "src/chain.py"]
NAME = "nnps"
ARITY = {**{t: 1 for t in vocab.NNPS_IDS}, vocab.EOS: 0}   # a program is a chain closed by <eos>
MAX_NODES = 6                                              # up to 5 primitives + <eos>


def _import():
    src = os.path.join(ROOT, "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    import dsl
    import proposers
    if dsl.NAMES != vocab.NNPS_OPS:
        raise RuntimeError("pinned DSL primitives differ from the shared vocabulary")
    return dsl, proposers


def make_tasks(seed: int, n: int) -> list[dict]:
    dsl, _ = _import()
    rng = random.Random(seed)
    tasks = []
    for _ in range(n):
        prog, ins, outs = dsl.make_task(rng, "idiom")
        gen_ins = dsl.sample_inputs(rng)
        tasks.append({"ins": ins, "outs": outs, "feat": list(dsl.features(ins, outs)),
                      "hidden": {"prog": prog, "gen_ins": gen_ins, "gen_outs": [dsl.run(prog, x) for x in gen_ins]}})
    return tasks


def key(task: dict) -> str:
    return digest([task["ins"], task["outs"]])


def prompt_text(task: dict) -> str:
    return "".join(map(str, task["feat"]))


class Proposer:
    """The project's proposer interface (root / probs / child) backed by an axiom-loop scorer."""

    def __init__(self, scorer):
        self.scorer = scorer
        self.name = f"axiom-loop:{scorer.name}"
        self._dsl, _ = _import()

    def root(self, feat):
        return (vocab.prompt_ids(NAME, "".join(map(str, feat))), ())

    def probs(self, state, depth):
        prompt, prefix = state
        p = self.scorer.dist(prompt + [vocab.NNPS_IDS[t] for t in prefix], [*vocab.NNPS_IDS, vocab.EOS])
        return p, state

    def child(self, aux, depth, token):
        prompt, prefix = aux
        return (prompt, prefix + (token,))


def verify(task: dict, prog) -> bool:
    dsl, _ = _import()
    return prog is not None and all(dsl.run(list(prog), x) == y for x, y in zip(task["ins"], task["outs"]))


def solve(scorer, task: dict, budget: int) -> dict:
    dsl, proposers = _import()
    n, prog = proposers.search(Proposer(scorer), task, budget)
    ok = verify(task, prog)
    h = task["hidden"]
    correct = ok and all(dsl.run(list(prog), x) == y for x, y in zip(h["gen_ins"], h["gen_outs"]))
    answer = [vocab.NNPS_IDS[t] for t in prog] if ok else None
    return {"cost": n if ok else budget + 1, "verified": ok, "correct": correct, "answer": answer}


def render(answer: list[int]) -> str:
    return " ".join(vocab.TOKENS[t][2:] for t in answer)


def recheck(task: dict, answer: list[int]) -> bool:
    return verify(task, [vocab.NNPS_IDS.index(t) for t in answer])


# ---------------------------------------------------------------------------
# Equal-compute engine adapter (axiom_loop.engine)
# ---------------------------------------------------------------------------
from ..engine import Grammar, TaskCtx  # noqa: E402

END = len(vocab.NNPS_IDS)                # local index of the token that closes a program
GRAMMAR = Grammar(ids=(*vocab.NNPS_IDS, vocab.EOS), arity=(1,) * END + (0,), max_nodes=MAX_NODES)
VERIFY_TICKS = 5.0                       # scripts/calibrate.py


def context(task: dict) -> TaskCtx:
    dsl, _ = _import()
    ins, outs = task["ins"], task["outs"]

    def check(prefix):
        prog = list(prefix[:-1])
        return all(dsl.run(prog, x) == y for x, y in zip(ins, outs))

    text = prompt_text(task)
    return TaskCtx(NAME, vocab.prompt_ids(NAME, text), GRAMMAR, check, VERIFY_TICKS, task,
                   vocab.bag_prompt_ids(NAME, text))


def to_answer(prefix) -> list[int]:
    return [vocab.NNPS_IDS[t] for t in prefix[:-1]]       # vocab.sequence adds the closing token


def bag_tokens(answer: list[int]) -> list[int]:
    return [*answer, vocab.EOS]                           # the closing token's share sets the length


def to_local(answer) -> tuple[int, ...]:
    return (*(vocab.NNPS_IDS.index(t) for t in answer), END)


def novel_key(task: dict) -> str:
    return key(task)


def truth(task: dict, prefix) -> bool:
    """Audit only: does the answer also match the hidden program on inputs the judge never saw?"""
    dsl, _ = _import()
    h = task["hidden"]
    return all(dsl.run(list(prefix[:-1]), x) == y for x, y in zip(h["gen_ins"], h["gen_outs"]))


def nondegenerate(ins, outs) -> bool:
    """The six conditions dsl.make_task puts on its own tasks."""
    if any(o is None for o in outs) or sum(1 for o in outs if o) < 4 or sum(len(o) for o in outs) < 6:
        return False
    if len({tuple(o) for o in outs}) < 3 or outs == ins:
        return False
    return max(abs(v) for o in outs for v in o) <= 999


def dream(prefix, rng) -> dict | None:
    """A practice task made from a program of the loop's own choosing, run by the project's executor."""
    dsl, _ = _import()
    prog = list(prefix[:-1])
    if not prog:
        return None
    ins = dsl.sample_inputs(rng)
    outs = [dsl.run(prog, a) for a in ins]
    if not nondegenerate(ins, outs):
        return None
    gen_ins = dsl.sample_inputs(rng)
    return {"ins": ins, "outs": outs, "feat": list(dsl.features(ins, outs)),
            "hidden": {"prog": prog, "gen_ins": gen_ins, "gen_outs": [dsl.run(prog, x) for x in gen_ins]}}
