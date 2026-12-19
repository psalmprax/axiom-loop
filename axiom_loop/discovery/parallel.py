"""Reproduce the paired list comparison and time scheduling on the same ranking."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import statistics
import subprocess
from tempfile import TemporaryDirectory
import time

from ..core import IntegrityError, file_digest
from ..domains import nnps
from ..research.cohort import load, dump
from ..synthesis import short, scale


def build(path, workers):
    if not 1 <= workers <= 16:
        raise ValueError("use 1 to 16 workers")
    here = Path(__file__).parent
    parts = []
    for src in ("deep/frontier.cpp", "synthesis/batch.cpp"):
        source = (here.parent / src).read_text()
        if source.count("\nint main()") != 1:
            raise IntegrityError("changed native source")
        parts.append(source.split("\nint main()")[0])
    parts.append((here / "parallel.cpp").read_text())
    subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-O3", "-pthread",
                    f"-DWORKERS={workers}", "-x", "c++", "-", "-o", str(path)], text=True,
                   input="\n".join(parts), timeout=90, check=True)
    return path.resolve()


def compare(root, previous, dest, workers=6, shards=10, repeats=6):
    if dest.exists() or min(shards, repeats) < 1:
        raise ValueError("invalid counts or reused output")
    pin = scale.pins("nnps")
    plan = load(root / "nnps/plan.json")
    if file_digest(root / "compact.json") != plan["model"] or shards > plan["shards"]:
        raise IntegrityError("wrong model or sample")
    old, new = (load(p)["programs"] for p in (previous, root / "compact.json"))
    counts = Counter()
    samples = {"control": [], "serial": [], "parallel": []}
    with TemporaryDirectory() as work:
        single = short.build(Path(work) / "single")
        multi = build(Path(work) / "multi", workers)
        for i in range(shards):
            receipt = load(root / f"nnps/{i}.json")
            tasks = nnps.make_tasks(receipt["seed"], receipt["n"])
            path = root / f"nnps/{i}.jsonl.gz"
            if file_digest(path) != receipt["sha256"]:
                raise IntegrityError("changed result file")
            with gzip.open(path) as f:
                rows = [json.loads(x) for x in f]
            prior = list(short.predict(multi, old, tasks))
            revised = list(short.predict(multi, new, tasks))
            for t, (key, p, right, steps), (a, cost, _), (b, actual, _) in zip(
                    tasks, rows, prior, revised, strict=True):
                left = bool(a and nnps.truth(t, a))
                if (nnps.key(t) != key or (list(b) if b else None) != p or actual != steps
                        or bool(b and nnps.truth(t, b)) != right):
                    raise IntegrityError("native replay changed")
                counts.update(n=1, old=left, new=right, old_steps=cost, new_steps=steps,
                              wins=right and not left, losses=left and not right)
            if i == 0:
                choices = [("control", single, old, prior), ("serial", single, new, revised),
                           ("parallel", multi, new, revised)]
                for k in range(repeats):
                    order = choices[k%3:]+choices[:k%3]
                    for name, binary, bank, expected in (order if k%2 == 0 else order[::-1]):
                        start = time.perf_counter()
                        got = list(short.predict(binary, bank, tasks))
                        samples[name].append(time.perf_counter()-start)
                        if got != expected:
                            raise IntegrityError("solver order affected result")
            print(i, dict(counts), flush=True)
    pin.check()
    dump(dest, dict(counts=counts, sample_size=plan["size"], workers=workers, previous=file_digest(previous),
                    model=plan["model"], seconds=samples,
                    medians={k: statistics.median(v) for k, v in samples.items()}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "previous", "dest"):
        p.add_argument(key, type=Path)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--shards", type=int, default=10)
    p.add_argument("--repeats", type=int, default=6)
    compare(**vars(p.parse_args()))
