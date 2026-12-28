"""Fresh-process SIGKILL replay of the actual fixed-turn beam-ranker study."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
import signal
import os

from axiom_loop.investigation import ranker_resume as rr

ARGS = dict(seeds=[1], pre_turns=2, post_turns=2, chooser_turns=2, h=8,
            tasks=2, width=12, chooser_tasks=4, chooser_width=24)


def worker(folder, mode):
    if mode == "interrupt":
        save = rr._save
        def kill_point(path, data):
            save(path, data)
            if path.name == "rl-1.ckpt" and data["done"] == 1:
                print("durable-rl-turn-1", flush=True)
                # The parent kills us after the actual atomic write and dir fsync.
                time.sleep(120)
        rr._save = kill_point
    report = rr.train(folder, **ARGS, resume=mode == "resume")
    print(json.dumps(report), flush=True)


def equal(a, b):
    import torch
    if isinstance(a, torch.Tensor):
        return isinstance(b, torch.Tensor) and torch.equal(a, b)
    if type(a) != type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def benchmark(root):
    root.mkdir(exist_ok=False, parents=True)
    full, part = root / "full", root / "part"
    command = [sys.executable, __file__]
    subprocess.run(command + [str(full), "--worker", "full"], check=True)
    with subprocess.Popen(command + [str(part), "--worker", "interrupt"], text=True, stdout=subprocess.PIPE) as proc:
        marker = proc.stdout.readline().strip()
        if marker != "durable-rl-turn-1":
            proc.kill()
            raise RuntimeError(f"unexpected marker: {marker!r}")
        os.kill(proc.pid, signal.SIGKILL)
        exit_code = proc.wait(timeout=10)
        if exit_code != -signal.SIGKILL:
            raise RuntimeError("interruption not a SIGKILL")
    subprocess.run(command + [str(part), "--worker", "resume"], check=True)
    results = {}
    for name in ("pre-1", "post-1", "rl-1", "chooser"):
        a, b = rr._read(full / (name + ".ckpt")), rr._read(part / (name + ".ckpt"))
        results[name] = {key: equal(a[key], b[key]) for key in a}
        if not all(results[name].values()):
            raise RuntimeError(f"replay mismatch: {name}")
    report = {"exit_code": exit_code, "schedule": ARGS, "fields": results,
              "final_report": json.loads((part / "train.json").read_text())}
    (root / "receipt.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--worker", choices=("full", "interrupt", "resume"))
    args = p.parse_args()
    if args.worker:
        worker(args.folder, args.worker)
    else:
        benchmark(args.folder)
