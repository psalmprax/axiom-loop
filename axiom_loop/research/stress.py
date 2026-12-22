"""Distribution shift probes. These intentionally have no promotion rights."""
import random

from .. import rsi
from ..core import VerifierPin, digest
from ..domains import apedp, maggrav as mag, nnps
from . import verify
from .discovery import evolve_law, transfer_audit
from .train import law_task


def shifted(domain, length, rng, seen):
    """Uniform programs and uniformly split trees at a fixed planted size."""
    for _ in range(5000):
        if domain == "nnps":
            prog = tuple(rng.randrange(nnps.END) for _ in range(length))
            t = nnps.dream((*prog, nnps.END), rng)
        else:
            tree = mag._random_tree(rng, length)
            t = law_task(mag.to_local(mag.from_tree(tree)), rng)
            if t:
                t["hidden"] = {"law": repr(tree)}
        if t:
            key = rsi.DOMAINS[domain].novel_key(t)
            if key not in seen:
                seen.add(key)
                return t
    raise RuntimeError("exhausted challenge draw")


def stress(controller, budget, forbidden, seed=112, n=20, transfer=0):
    if n < 1 or transfer < 0:
        raise ValueError("invalid probe counts")
    rng = random.Random(seed)
    report = {"seed": seed, "challenges": []}
    for domain, lengths in (("nnps", (10, 25)), ("mag", (15, 31))):
        mod = rsi.DOMAINS[domain]
        for length in lengths:
            tasks = [shifted(domain, length, rng, forbidden[domain]) for _ in range(n)]
            row = {"domain": domain, "planted": length, "digest": digest(tasks), "tasks": n,
                   "accepted": 0, "correct": 0, "evolution": []}
            for i, t in enumerate(tasks):
                visible = {k: v for k, v in t.items() if k != "hidden"}
                result = controller.solve(domain, visible, budget[domain], extended=True)
                if result.answer:
                    row["accepted"] += 1
                    row["correct"] += int(mod.truth(t, result.answer))
                if domain == "mag":
                    # One held-out verdict per frozen prediction. No retry.
                    answer, history = evolve_law(t["train"], controller.index["mag"].macros, seed+i)
                    verified = verify.checker("mag", visible, True)(answer) and verify.replay("mag", visible, answer)
                    row["evolution"].append({"generations": len(history), "tested": history[-1]["tested"],
                                             "verified": verified, "correct": verified and mag.truth(t, answer),
                                             "expression": mag.render(mag.to_answer(answer))})
            report["challenges"].append(row)
    if transfer:
        pin = VerifierPin.create("apedp", apedp.ROOT, apedp.PIN_FILES)
        report["transfer"] = {"commit": pin.commit,
                              "rows": transfer_audit(controller.index["mag"], seed+200, transfer)}
        pin.check()
    return report
