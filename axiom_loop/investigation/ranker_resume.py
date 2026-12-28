"""Resumable fixed-turn ranker research study; not the historical timed protocol."""
import argparse
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import platform
import struct
import sys

import torch

from ..checkpoint_io import atomic_bytes, checkpoint_lock
from ..training_checkpoint import tensor_digest
from . import ranker as rk

MAGIC = b"AXLOOP-RANKER-CKPT\x01"


class RankerPaused(RuntimeError):
    """Study paused after a durably committed complete outer turn."""


def _bytes(data):
    stream = io.BytesIO()
    torch.save(data, stream)
    return stream.getvalue()


def _save(path, data):
    raw = _bytes(data)
    atomic_bytes(path, MAGIC + struct.pack("<Q", len(raw)) + sha256(raw).digest() + raw)


def _read(path):
    raw = path.read_bytes()
    start = len(MAGIC)
    if not raw.startswith(MAGIC) or len(raw) < start + 40:
        raise ValueError("invalid ranker checkpoint header")
    payload = raw[start + 40:]
    if struct.unpack("<Q", raw[start:start + 8])[0] != len(payload) or sha256(payload).digest() != raw[start + 8:start + 40]:
        raise ValueError("ranker checkpoint length/checksum mismatch")
    return torch.load(io.BytesIO(payload), map_location="cpu", weights_only=True)


def _identity():
    paths = (Path(__file__), Path(rk.__file__), Path(__file__).parents[1] / "checkpoint_io.py")
    return {"code": {p.name: sha256(p.read_bytes()).hexdigest() for p in paths},
            "runtime": {"python": list(sys.version_info[:3]), "torch": str(torch.__version__),
                        "torch_config": sha256(torch.__config__.show().encode()).hexdigest(),
                        "machine": platform.machine(), "capability": torch.backends.cpu.get_cpu_capability(),
                        "threads": torch.get_num_threads(), "interop": torch.get_num_interop_threads(),
                        "mkldnn": torch.backends.mkldnn.enabled,
                        "precision": torch.get_float32_matmul_precision(),
                        "deterministic": torch.are_deterministic_algorithms_enabled()}}


def _phase(folder, name, stage, seed, total, tasks, width, h, parent, ends, identity, budget):
    cpu = torch.device("cpu")
    torch.manual_seed(seed)
    guide = rk.Ranker(h)
    if parent is not None:
        guide.load_state_dict(parent)
    if stage == "chooser":
        torch.manual_seed(77)
        net = rk.Chooser()
        g = torch.Generator().manual_seed(77)
    else:
        net = guide
        g = torch.Generator().manual_seed(seed * 10 + ("pre", "post", "rl").index(stage))
    lr = 1e-3 if stage == "pre" else 5e-4
    opt = torch.optim.AdamW(net.parameters(), lr, weight_decay=.01)
    scaler = torch.amp.GradScaler("cpu", enabled=False)
    pool, cur = rk.Pool(g, cpu), rk.Curriculum()
    losses, log, done, list_count = [], [], 0, 0
    pin = dict(identity, name=name, total=total, initial=tensor_digest(net.state_dict()),
               parent=None if parent is None else tensor_digest(parent))
    path = folder / (name + ".ckpt")

    def commit():
        _save(path, {"identity": pin, "done": done, "model": net.state_dict(), "optimizer": opt.state_dict(),
                     "scaler": scaler.state_dict(), "pool": pool.left, "generator": g.get_state(),
                     "torch_rng": torch.get_rng_state(), "curriculum": vars(cur), "losses": losses,
                     "log": log, "list_count": list_count})

    if path.exists():
        saved = _read(path)
        if saved["identity"] != pin:
            raise ValueError("ranker checkpoint identity mismatch")
        done, list_count = saved["done"], saved["list_count"]
        expected = 0 if stage == "chooser" else (done + 1) // 2 if stage == "rl" else done
        if type(done) is not int or not 0 <= done <= total or list_count != expected or len(saved["losses"]) != expected:
            raise ValueError("invalid ranker checkpoint cursor")
        if any(not math.isfinite(x) for x in saved["losses"]):
            raise ValueError("invalid ranker loss")
        current = net.state_dict()
        if (saved["model"].keys() != current.keys()
                or any(current[k].shape != v.shape or current[k].dtype != v.dtype
                       or not v.isfinite().all() for k, v in saved["model"].items())):
            raise ValueError("invalid ranker model state")
        net.load_state_dict(saved["model"], strict=True)
        opt.load_state_dict(saved["optimizer"])
        scaler.load_state_dict(saved["scaler"])
        g.set_state(saved["generator"])
        torch.set_rng_state(saved["torch_rng"])
        pool.left = saved["pool"]
        vars(cur).update(saved["curriculum"])
        losses, log = saved["losses"], saved["log"]
    else:
        commit()

    while done < total:
        if budget is not None and budget[0] == 0:
            raise RankerPaused(f"paused at {name}, turn {done}")
        if stage == "chooser":
            rk.chooser_turn(guide, net, opt, ends, pool, g, cpu, width, tasks, log)
        else:
            p = (done + 1) / total
            for group in opt.param_groups:
                group["lr"] = lr * (p / .02 if p < .02 else .51 + .49 * math.cos(math.pi * p))
            if stage == "rl" and done % 2:
                rk.reinforce(net, opt, scaler, ends, cur, pool, g, cpu)
            else:
                value = rk.list_turn(net, opt, scaler, stage, list_count, pool, g, ends, tasks, width)
                if not math.isfinite(value):
                    raise ValueError("nonfinite ranker loss; checkpoint not advanced")
                losses.append(value)
                list_count += 1
        done += 1
        commit()
        if budget is not None:
            budget[0] -= 1
    if stage == "chooser":
        last = log[-max(1, len(log) // 4):]
        report = {"groups": len(log), "first_right": sum(a for a, _ in last) / max(1, len(last)),
                  "chosen_right": sum(b for _, b in last) / max(1, len(last)), "last": len(last)}
    else:
        report = {"programs": list_count * tasks, "loss": sum(losses[-12:]) / max(1, len(losses[-12:])),
                  "rl": vars(cur) if stage == "rl" else None}
    report.update(stage=stage, turns=total, protocol="fixed-turn-v1")
    return net.state_dict(), report


def train(folder, seeds, pre_turns, post_turns, chooser_turns, *, h=192, tasks=144, width=64,
          chooser_tasks=16, chooser_width=256, threads=1, resume=False, stop_after=None):
    """Same ranker/chooser training operations, with a new deterministic turn budget.

    All completed outer turns (list minibatches, one reinforcement group batch,
    or chooser batch) are atomic units. Incomplete work inside a turn can be lost.
    CPU only. Legacy timed weights and logs are never silently adopted.
    """
    folder = Path(folder)
    seeds = list(seeds)
    counts = (pre_turns, post_turns, chooser_turns, tasks, width, chooser_tasks, chooser_width, threads, h)
    if not seeds or len(set(seeds)) != len(seeds) or any(type(s) is not int or s < 0 for s in seeds):
        raise ValueError("unique nonnegative integer seeds required")
    if any(type(x) is not int or x < 1 for x in counts) or (stop_after is not None and (type(stop_after) is not int or stop_after < 1)):
        raise ValueError("positive integer schedule required")
    previous_threads = torch.get_num_threads()
    previous_deterministic = torch.are_deterministic_algorithms_enabled()
    previous_warn_only = torch.is_deterministic_algorithms_warn_only_enabled()
    previous_rng = torch.get_rng_state()
    try:
        torch.set_num_threads(threads)
        torch.use_deterministic_algorithms(True)
        return _train(folder, seeds, counts, stop_after, resume)
    finally:
        torch.set_num_threads(previous_threads)
        torch.use_deterministic_algorithms(previous_deterministic, warn_only=previous_warn_only)
        torch.set_rng_state(previous_rng)


def _train(folder, seeds, counts, stop_after, resume):
    pre_turns, post_turns, chooser_turns, tasks, width, chooser_tasks, chooser_width, threads, h = counts
    ident = dict(_identity(), protocol="fixed-turn-v1", seeds=seeds, counts=list(counts))
    manifest = folder / "ranker-study.json"
    with checkpoint_lock(manifest):
        if manifest.exists() != resume:
            raise ValueError("explicit resume required" if manifest.exists() else "no ranker study to resume")
        if manifest.exists():
            if json.loads(manifest.read_text()) != ident:
                raise ValueError("ranker study identity mismatch")
        else:
            if any(folder.glob("*.pt")) or any(folder.glob("*.ckpt")) or (folder / "train.json").exists():
                raise ValueError("legacy or orphaned study artifacts; use a fresh directory")
            atomic_bytes(manifest, json.dumps(ident, sort_keys=True).encode())
        ends = rk.Endings(torch.device("cpu"))
        budget = None if stop_after is None else [stop_after]
        reports = {}
        first_post = None
        for seed in seeds:
            parent = None
            for stage, total in (("pre", pre_turns), ("post", post_turns), ("rl", post_turns)):
                name = f"{stage}-{seed}"
                weights, reports[name] = _phase(folder, name, stage, seed, total, tasks, width, h, parent, ends, ident, budget)
                atomic_bytes(folder / (name + ".pt"), _bytes(weights))
                if stage == "pre":
                    parent = weights
                elif stage == "post" and seed == seeds[0]:
                    first_post = weights
        weights, reports["chooser"] = _phase(folder, "chooser", "chooser", 77, chooser_turns,
                                             chooser_tasks, chooser_width, h, first_post, ends, ident, budget)
        atomic_bytes(folder / "chooser.pt", _bytes(weights))
        atomic_bytes(folder / "train.json", json.dumps(reports, sort_keys=True).encode())
        return reports


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
    for name in ("pre-turns", "post-turns", "chooser-turns"):
        p.add_argument("--" + name, type=int, required=True)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--stop-after", type=int)
    args = p.parse_args()
    try:
        print(json.dumps(train(args.folder, args.seeds, args.pre_turns, args.post_turns, args.chooser_turns,
                               resume=args.resume, stop_after=args.stop_after), indent=2))
    except RankerPaused as exc:
        print(exc)
        sys.exit(75)
