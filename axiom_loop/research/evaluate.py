"""One fixed-horizon cost certificate per frozen challenger. No final-task selection."""
from collections import Counter
from copy import copy
from time import perf_counter

from .. import cert, memory, rsi
from ..core import IntegrityError, Ledger, digest, file_digest
from .cohort import baseline, checked, dump, load
from .controller import ABLATIONS
from .train import restore
from .verify import replay


def score(controller, tasks, budget):
    rows = {}
    for d, mod in rsi.DOMAINS.items():
        rows[d] = []
        for t in tasks[d]:
            visible = {k: v for k, v in t.items() if k != "hidden"}
            r = controller.solve(d, visible, budget[d])
            rows[d].append([r.cost, r.answer, r.route, r.spent, r.checks])
    return rows


def metrics(tasks, rows, budget):
    result = {}
    for d, mod in rsi.DOMAINS.items():
        solved = correct = 0
        costs = []
        flags = []
        for task, (cost, ans, *_) in zip(tasks[d], rows[d], strict=True):
            if ans is not None:
                if not 0 <= cost <= budget[d] or not replay(d, task, ans):
                    raise IntegrityError("failed independent audit")
                solved += 1
            elif cost != budget[d]+1:
                raise IntegrityError("bad failure score")
            flags.append(bool(ans is not None and mod.truth(task, ans)))
            correct += flags[-1]
            costs.append(cost/(budget[d]+1))
        result[d] = dict(n=len(flags), solved=solved, correct=correct, cost=sum(costs), flags=flags)
    return result


def compare(tasks, results, reference, budget):
    current = metrics(tasks, results, budget)
    previous = metrics(tasks, reference, budget)
    for d in current:
        a, b = current[d].pop("flags"), previous[d].pop("flags")
        current[d]["wins"] = sum(x and not y for x, y in zip(a, b))
        current[d]["losses"] = sum(y and not x for x, y in zip(a, b))
    return {"controller": current, "baseline": previous}


def certificate(plan, seed, rows, reference):
    k, alpha = cert.AlphaSpender(plan["alpha"], plan["prior_attempts"] + seed).next()
    test = cert.Test("portfolio", f"seed-{seed}", plan["parent"]["weights"], k, alpha)
    for d, cap in plan["budget"].items():
        if len(rows[d]) != plan["gate"] or len(reference[d]) != plan["gate"]:
            raise IntegrityError("incomplete certificate")
        test.add(d, [x[0] for x in rows[d]], [x[0] for x in reference[d]], cap+1)
    test.decide(last=True)
    return test.record()


def evaluate_seed(args):
    run, data, out, seed, refdir, ablate = args
    seals = load(data / "seals.json")
    plan = checked(data, "plan.json", seals)
    _, folder, _, _, records = baseline(run)
    if records[-1]["hash"] != plan["ledger"] or not 0 <= seed < plan["seeds"]:
        raise IntegrityError("invalid run or seed")
    dest = out / str(seed)
    ledger = Ledger(dest / "ledger.jsonl")
    log = ledger.records()
    if ([r["kind"] for r in log] != ["start", "freeze"] or log[0]["payload"] !=
            {"seed": seed, "cohort": digest(seals), "source": plan["snapshot"]}):
        raise IntegrityError("candidate not freshly frozen for this experiment")
    manifest = log[1]["payload"]
    controller = restore(load(folder / memory.FILE), dest / "candidate", manifest)
    reference = checked(refdir, f"reference-{seed}.json", load(refdir / "seals.json"))
    if reference["cohort"] != digest(seals):
        raise IntegrityError("different reference tasks")
    gate = checked(data, f"gate-{seed}.json", seals)
    budget = plan["budget"]
    rows = score(controller, gate, budget)
    decision = certificate(plan, seed, rows, reference["gate"])
    dump(dest / "evidence.json", {"current": rows, "reference": reference["gate"]})
    ledger.append_many([("certificate", dict(decision, evidence=file_digest(dest / "evidence.json")))],
                       expected_head=ledger.head)
    # Candidates are assessed even when rejected. The deployable result must
    # retain the incumbent on those seeds.
    tasks = checked(data, f"test-{seed}.json", seals)
    start = perf_counter()
    final = score(controller, tasks, budget)
    elapsed = perf_counter()-start
    report = {"seed": seed, "decision": decision, "evaluation_seconds": elapsed,
              "architecture": manifest["width"], "policy": manifest["changes"],
              "model": digest(manifest["files"]), "cohort": digest(seals),
              "paired": compare(tasks, final, reference["test"], budget),
              "routes": {d: dict(Counter(x[2] or "unsolved" for x in rows)) for d, rows in final.items()},
              "ablations": {}}
    raw = {"candidate": final, "reference": reference["test"]}
    if ablate:
        sample = {d: v[:ablate] for d, v in tasks.items()}
        control = {d: v[:ablate] for d, v in final.items()}
        for name in ABLATIONS:
            clone = copy(controller)
            clone.disabled = name
            raw[name] = score(clone, sample, budget)
            report["ablations"][name] = compare(sample, raw[name], control, budget)
    dump(dest / "raw.json", raw)
    report["raw_sha256"] = file_digest(dest / "raw.json")
    dump(dest / "result.json", report)
    ledger.append_many([("evaluation", {"sha256": file_digest(dest / "result.json")})],
                       expected_head=ledger.head)
    return seed, decision["status"]
