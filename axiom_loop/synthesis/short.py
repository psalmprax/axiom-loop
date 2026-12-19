"""Compile a frozen program library. The native process sees visible pairs only."""
from pathlib import Path
import subprocess

from ..core import IntegrityError
from ..domains import nnps
from ..research import verify
from ..research.cohort import load


def build(path):
    here = Path(__file__).parent
    original = (here.parent / "deep/frontier.cpp").read_text()
    if original.count("\nint main()") != 1:
        raise IntegrityError("changed frontier entry point")
    unit = original.split("\nint main()")[0] + (here / "batch.cpp").read_text()
    subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-O3",
                    "-x", "c++", "-", "-o", str(path)], text=True, input=unit, timeout=90, check=True)
    return path.resolve()


def predict(binary, library, tasks, fallback=True):
    rows = [f"{len(library)} {len(tasks)} {int(fallback)}"]
    for p in library:
        if not 1 <= len(p) <= 5 or any(type(t) is not int or not 0 <= t < 24 for t in p):
            raise ValueError("invalid library instruction")
        rows.append("".join(chr(97+t) for t in p))
    for task in tasks:
        for key in ("ins", "outs"):
            if len(task[key]) != 5:
                raise ValueError("expected five visible examples")
            for seq in task[key]:
                if len(seq) > 12 or any(type(x) is not int or abs(x) > 10**9 for x in seq):
                    raise ValueError("invalid integers")
                rows.append(" ".join(map(str, (len(seq), *seq))))
    result = subprocess.run([str(binary)], input="\n".join(rows)+"\n", timeout=600,
                            capture_output=True, check=True, text=True)
    for task, row in zip(tasks, result.stdout.splitlines(), strict=True):
        steps, rank, *ops = map(int, row.split())
        if not 0 <= rank <= len(library) or steps < 0 or len(ops) > 5:
            raise IntegrityError("invalid search output")
        answer = (*ops, nnps.END) if ops else None
        if answer and not (verify.replay("nnps", task, answer) and nnps.verify(task, ops)):
            raise IntegrityError("list replay mismatch")
        if not fallback and answer and (not rank or list(library[rank-1]) != ops):
            raise IntegrityError("incorrect rank")
        yield answer, steps, rank


def list_rows(seed, n, model, binary):
    tasks = nnps.make_tasks(seed, n)
    programs = load(model)["programs"]
    for t, (a, steps, _) in zip(tasks, predict(binary, programs, tasks), strict=True):
        yield [nnps.key(t), a, bool(a and nnps.truth(t, a)), steps]
