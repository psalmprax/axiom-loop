"""Predict properties of intermediate states without teacher access at search time."""

import argparse
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from ..core import digest
from ..discovery import landmarks as lm
from ..discovery import programs
from ..research import stress
from ..research.cohort import dump, load
from ..synthesis.scale import pins

SEEDS = (623811, 217705, 920341)
ARMS = ("plain", "forward", "mean", "predicted", "weighted", "adaptive", "neural")


def properties(xs):
    def row(x):
        n = max(1, len(x))
        return [
            len(x) / 12,
            sum(v >= 0 for v in x) / n,
            sum(v % 2 == 0 for v in x) / n,
            min(1.0, np.log2(1 + max(map(abs, x), default=0)) / 10),
            int(x == sorted(x)),
        ]

    return np.array([row(x) for x in xs])


def features(t):
    x, y = properties(t["ins"]), properties(t["outs"])
    f = np.column_stack((x, y, x * y, abs(x - y)))
    return np.column_stack((np.ones(5), f, np.tile(f.mean(axis=0), (5, 1))))


def targets(t):
    return np.stack(
        [properties(lm.outputs(t["hidden"]["prog"][:d], t["ins"])) for d in (5, 10, 15, 20)], axis=1
    ).reshape(5, -1)


def network(x, y):
    import torch

    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(8731)
        net = torch.nn.Sequential(
            torch.nn.Linear(x.shape[1], 64), torch.nn.Tanh(), torch.nn.Linear(64, y.shape[1])
        )
        opt = torch.optim.AdamW(net.parameters(), lr=0.004)
        a, b = torch.as_tensor(x, dtype=torch.float32), torch.as_tensor(y, dtype=torch.float32)
        for _ in range(400):
            j = torch.randint(len(a), (256,))
            loss = (net(a[j]) - b[j]).square().mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
        return [v.detach().double().numpy() for v in net.parameters()]


def fit(tasks):
    x = np.vstack([features(t) for t in tasks])
    y = np.vstack([targets(t) for t in tasks])

    def ridge(weights):
        xt = x.T * weights
        return np.linalg.solve(xt @ x + np.eye(x.shape[1]), xt @ y)

    base = ridge(np.ones(len(x)))
    # One extra fit emphasizing training cases with the largest checkpoint errors.
    residual = abs(x @ base - y).mean(axis=1)
    weights = 0.5 + (residual >= np.median(residual))
    return {
        "mean": y.mean(axis=0),
        "predicted": base,
        "weighted": ridge(weights),
        "neural": network(x, y),
    }


def plan(t, models, arm):
    guide, width = np.zeros((4, 5, 5)), 512
    if arm not in ARMS:
        raise ValueError("unknown arm")
    if arm in ("plain", "forward"):
        return width, [int(arm == "plain"), *guide.ravel()]
    if arm == "mean":
        pred = np.tile(models["mean"], (5, 1))
    elif arm == "neural":
        u, b, v, c = models["neural"]
        pred = np.tanh(features(t) @ u.T + b) @ v.T + c
    else:
        pred = features(t) @ models["weighted" if arm == "weighted" else "predicted"]
    guide = pred.clip(0, 1).reshape(5, 4, 5).transpose(1, 0, 2)
    if arm == "adaptive":
        width = 256 if guide[1, :, 0].mean() < 0.25 else 768
    return width, [2, *guide.ravel()]


def execute(job):
    binary, ops, t, models, arm, budget = job
    start = perf_counter()
    width, guide = plan(t, models, arm)
    work = []
    for mode in range(3):
        p, counters = programs.search(binary, [t], ops, 25, budget, width, mode, guidance=guide)
        work.append(counters["steps"])
        if p:
            break
    return {"p": p, "work": work, "width": width}, perf_counter() - start


def draw(train, n):
    seen, rng = set(), random.Random(349815)
    practice = [stress.shifted("nnps", 25, rng, seen) for _ in range(train)]
    held = []
    for seed in SEEDS:
        rng = random.Random(seed)
        held.extend(stress.shifted("nnps", 25, rng, seen) for _ in range(n))
    sources = {tuple(t["hidden"]["prog"]) for t in practice + held}
    lm.require(len(sources) == train + 3 * n, "repeated source")
    return practice, held


def evaluate(held, models, rows, budget):
    dsl, _ = lm.nnps._import()
    result = {
        k: {
            "visible": 0,
            "hidden5": 0,
            "strict": 0,
            "work": 0,
            "widths": {},
            "changed": 0,
            "strict_indices": [],
        }
        for k in ARMS
    }
    errors = {k: [] for k in models}
    for i, (t, row) in enumerate(zip(held, rows, strict=True)):
        lm.require(set(row) == set(ARMS), "wrong conditions")
        target = targets(t).reshape(5, 4, 5).transpose(1, 0, 2)
        xs = dsl.sample_inputs(random.Random(994801 + i), n_ex=64)
        lm.require(not any(x in t["ins"] + t["hidden"]["gen_ins"] for x in xs), "overlap")
        expected = lm.outputs(t["hidden"]["prog"], xs)
        for arm, rec in row.items():
            totals = result[arm]
            width, guide = plan(t, models, arm)
            lm.require(width == rec["width"], "changed width")
            if arm in errors:
                errors[arm].append(abs(np.array(guide[1:]).reshape(4, 5, 5) - target).mean(axis=(1, 2)))
            work, p = rec["work"], rec["p"]
            lm.require(
                1 <= len(work) <= 3
                and all(type(k) is int and 0 <= k <= budget for k in work)
                and (p is not None or len(work) == 3),
                "steps",
            )
            totals["work"] += sum(work)
            totals["changed"] += p != row["plain"]["p"]
            counts = totals["widths"]
            counts[str(width)] = counts.get(str(width), 0) + 1
            if p is not None:
                lm.require(programs.checked(p, [t], 25), "bad proposal")
                totals["visible"] += 1
                ok = lm.nnps.truth(t, [*p, lm.nnps.END])
                totals["hidden5"] += ok
                if ok and lm.outputs(p, xs) == expected:
                    totals["strict"] += 1
                    totals["strict_indices"].append(i)
    return {
        "totals": result,
        "mean_absolute_error": {k: np.mean(v, axis=0).round(6).tolist() for k, v in errors.items()},
    }


def run(dest, train=720, n=40, budget=600000, workers=5):
    if (
        dest.exists()
        or not (1 <= train <= 5000 and 1 <= n <= 1000 and 1 <= workers <= 32)
        or not 100 <= budget <= 6000000
    ):
        raise ValueError("new destination and valid limits required")
    pin = pins("nnps")
    data, held = draw(train, n)
    start = perf_counter()
    models = fit(data)
    training = perf_counter() - start
    ops = load(lm.REPORTS / "operators.json")["ops"]
    rows, elapsed = [{} for _ in held], dict.fromkeys(ARMS, 0.0)
    with TemporaryDirectory() as folder, ProcessPoolExecutor(workers) as pool:
        exe = programs.build(Path(folder) / "trial", research=True)
        jobs = [
            (i, arm, (exe, ops, {k: t[k] for k in ("ins", "outs")}, models, arm, budget))
            for i, t in enumerate(held)
            for arm in ARMS
        ]
        for (i, arm, _), (answer, seconds) in zip(
            jobs, pool.map(execute, (job for _, _, job in jobs)), strict=True
        ):
            rows[i][arm] = answer
            elapsed[arm] += seconds
    stats = evaluate(held, models, rows, budget)
    pin.check()
    dump(
        dest,
        dict(
            project=pin.commit,
            seeds=SEEDS,
            training=train,
            per_seed=n,
            budget=budget,
            training_seconds=training,
            worker_seconds=elapsed,
            train_digest=digest(data),
            tasks=digest(held),
            operators=digest(ops),
            predictions=digest(rows),
            rows=rows,
            **stats,
        ),
    )
    return stats


def audit(path):
    pin = pins("nnps")
    data = load(path)
    train, n, budget = data["training"], data["per_seed"], data["budget"]
    lm.require(
        data["project"] == pin.commit
        and data["seeds"] == list(SEEDS)
        and 1 <= train <= 5000
        and 1 <= n <= 1000
        and 100 <= budget <= 6000000
        and data["operators"] == digest(load(lm.REPORTS / "operators.json")["ops"]),
        "protocol changed",
    )
    practice, held = draw(train, n)
    lm.require(
        digest(held) == data["tasks"]
        and digest(practice) == data["train_digest"]
        and digest(data["rows"]) == data["predictions"],
        "data changed",
    )
    stats = evaluate(held, fit(practice), data["rows"], budget)
    lm.require(data["totals"] == stats["totals"], "results changed")
    errors = stats["mean_absolute_error"]
    saved = data["mean_absolute_error"]
    lm.require(
        set(errors) == set(saved)
        and all(
            np.shape(saved[key]) == (4,) and np.allclose(saved[key], value, atol=2e-6, rtol=0.0)
            for key, value in errors.items()
        ),
        "prediction errors changed",
    )
    pin.check()
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    print(audit(args.dest) if args.audit else run(args.dest))
