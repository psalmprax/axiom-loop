"""Reconstruct the published long-task draws and check answers without running search."""
import argparse
from pathlib import Path
import random

from .. import rsi
from ..core import digest
from ..research import stress, verify
from ..research.cohort import load
from .audit import check
from .operators import certify
from .scale import pins


def separate(tokens):
    """Split a prefix expression into its left and right operand tokens."""
    check(len(tokens) >= 3 and tokens[0] in (0, 1, 2), "missing binary expression")
    pending = 1
    for i, t in enumerate(tokens[1:], 1):
        pending += 1 if t < 3 else -1
        if not pending and i+1 < len(tokens):
            return tokens[1:i+1], tokens[i+1:]
    raise ValueError("incomplete operands")


def check_operator(answer, code):
    """Match the reported operation to the actual answer before verifying its inverse."""
    check(code and len(code) <= 12, "invalid context depth")
    inner = answer
    for kind, other in code:
        check(kind in range(4) and inner[0] == min(kind, 2), "context operation changed")
        left, right = separate(inner)
        sibling, inner = (left, right) if kind == 3 else (right, left)
        check(sibling == other, "context operand changed")
    check(certify(code), "incorrect symbolic inverse")


def recheck(report):
    seed, n = report["seed"], report["n"]
    rng = random.Random(seed)
    tasks = []
    for d, length in (("nnps", 25), ("mag", 31)):
        seen = set()
        for i in range(n):
            tasks.append((d, stress.shifted(d, length, rng, seen), seed+i))
    # These draws had no collisions with the retired archive. Fail on any difference.
    check(digest(tasks) == report["tasks"], "task draw changed")
    recovered = 0
    for d, batch in (("nnps", tasks[:n]), ("mag", tasks[n:])):
        pin = pins(d)
        mod = rsi.DOMAINS[d]
        data = report["domains"][d]
        accepted = correct = previous = 0
        for (_, task, _), row in zip(batch, data["rows"], strict=True):
            answer = row["answer"]
            check(row["key"] == mod.novel_key(task), "task changed")
            check(int(row["previous"]) + int(row["recovered"]) == int(answer is not None),
                  "invalid answer provenance")
            if answer is not None:
                check(verify.replay(d, task, answer) and verify.checker(d, task, True)(answer),
                      "invalid extended answer")
                accepted += 1
                if d == "mag" and row["recovered"]:
                    check_operator(answer, row["operator"])
                    recovered += 1
            good = bool(answer and mod.truth(task, answer))
            check(good == row["correct"], "hidden outcome changed")
            correct += good
            previous += good and row["previous"]
        check([accepted, correct, previous] == [data[k] for k in ("accepted", "correct", "previous")],
              "wrong extended totals")
        pin.check()
    return recovered


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reports", nargs="+", type=Path)
    for path in p.parse_args().reports:
        print(path, recheck(load(path)), "recovered equation operators verified")
