"""Distributed seed workers on shared storage, evidence verification and read-only inference."""
import argparse
import fcntl
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .. import memory, rsi
from ..core import IntegrityError, Ledger, digest, file_digest
from ..solve import context
from .cohort import baseline, checked, dump, load
from .evaluate import certificate, evaluate_seed
from .stress import stress
from .train import fit_seed, restore


def harness():
    return digest({p.name: file_digest(p) for p in Path(__file__).parent.glob("*.py")})


def init(run, data, refs, out, ablate):
    _, _, _, _, records = baseline(run)
    seals = load(data / "seals.json")
    plan = checked(data, "plan.json", seals)
    if records[-1]["hash"] != plan["ledger"] or not 0 <= ablate <= plan["tests"]:
        raise IntegrityError("inconsistent experiment")
    out.mkdir(parents=True, exist_ok=False)
    dump(out / "protocol.json", {"harness": harness(), "seals": digest(seals),
                                  "reference": digest(load(refs / "seals.json")), "ablate": ablate})


def protocol(data, refs, out):
    settings = load(out / "protocol.json")
    if (settings["harness"] != harness() or settings["seals"] != digest(load(data / "seals.json"))
            or settings["reference"] != digest(load(refs / "seals.json"))):
        raise IntegrityError("research code or cohort changed")
    return settings


def work(args):
    run, data, refs, out, seed = args
    settings = protocol(data, refs, out)
    dest = out / str(seed)
    with (out / f"{seed}.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return seed, "busy"
        if not dest.exists():
            fit_seed((run, data, out, seed))
        log = Ledger(dest / "ledger.jsonl").records()
        if log and log[-1]["kind"] == "evaluation":
            verify_result(data, out, seed)
            return seed, "already evaluated"
        if not log or log[-1]["kind"] != "freeze":
            raise IntegrityError("partial seed, refusing to repeat a decision")
        protocol(data, refs, out)
        return evaluate_seed((run, data, out, seed, refs, settings["ablate"]))


def verify_result(data, out, seed):
    dest = out / str(seed)
    seals = load(data / "seals.json")
    plan = checked(data, "plan.json", seals)
    records = Ledger(dest / "ledger.jsonl").records()
    if [r["kind"] for r in records] != ["start", "freeze", "certificate", "evaluation"]:
        raise IntegrityError("incomplete seed")
    start, manifest, decision, final = [r["payload"] for r in records]
    if start != {"seed": seed, "cohort": digest(seals), "source": plan["snapshot"]}:
        raise IntegrityError("seed identity changed")
    if (decision["evidence"] != file_digest(dest / "evidence.json")
            or final["sha256"] != file_digest(dest / "result.json")):
        raise IntegrityError("evidence changed")
    evidence = load(dest / "evidence.json")
    result = load(dest / "result.json")
    rebuilt = certificate(plan, seed, evidence["current"], evidence["reference"])
    if (result["decision"] != rebuilt or decision != dict(rebuilt, evidence=decision["evidence"])
            or result["model"] != digest(manifest["files"])
            or result["raw_sha256"] != file_digest(dest / "raw.json")):
        raise IntegrityError("decision replay mismatch")
    return result, manifest


def summarize(data, out):
    plan = checked(data, "plan.json", load(data / "seals.json"))
    entries = [verify_result(data, out, seed)[0] for seed in range(plan["seeds"])]
    def total(pairs):
        return {arm: {d: {k: sum(p[arm][d][k] for p in pairs)
                          for k in ("n", "correct", "solved", "cost")}
                      for d in rsi.DOMAINS} for arm in ("controller", "baseline")}
    certified = [r["seed"] for r in entries if r["decision"]["status"] == "certified"]
    deploy = [r["paired"] if r["seed"] in certified else
              dict(r["paired"], controller=r["paired"]["baseline"]) for r in entries]
    return {"plan": plan, "certified": certified,
            "all_candidates": total([r["paired"] for r in entries]),
            "after_gate": total(deploy),
            "ablations": {name: total([r["ablations"][name] for r in entries])
                          for name in entries[0]["ablations"]},
            "seeds": entries}


def selected(run, data, out, seed):
    result, manifest = verify_result(data, out, seed)
    if result["decision"]["status"] != "certified":
        raise IntegrityError("challenger did not qualify, use the source run")
    _, folder, _, card, records = baseline(run)
    if records[-1]["hash"] != load(data / "plan.json")["ledger"]:
        raise IntegrityError("source changed")
    model = restore(load(folder / memory.FILE), out / str(seed) / "candidate", manifest)
    return model, card["budget"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["init", "work", "report", "solve", "stress"])
    for name in ("run", "data", "refs", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--seeds", nargs="+", type=int)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--ablate", type=int, default=50)
    parser.add_argument("--domain", choices=rsi.DOMAINS, default="nnps")
    parser.add_argument("--transfer", type=int, default=0)
    a = parser.parse_args()
    args = a.run, a.data, a.refs, a.out
    if a.command == "init":
        init(*args, a.ablate)
        return
    protocol(a.data, a.refs, a.out)
    n = load(a.data / "plan.json")["seeds"]
    if a.command == "work":
        seeds = a.seeds or list(range(n))
        if not set(seeds) <= set(range(n)) or len(set(seeds)) != len(seeds):
            parser.error("invalid seed list")
        with ProcessPoolExecutor(a.workers) as pool:
            for row in pool.map(work, [(*args, seed) for seed in seeds]):
                print(json.dumps(row), flush=True)
        return
    if a.command == "report":
        report = summarize(a.data, a.out)
        dump(a.out / "summary.json", report)
        print(json.dumps(report["after_gate"], indent=2))
        return
    if not 0 <= a.seed < n:
        parser.error("invalid seed")
    model, budget = selected(a.run, a.data, a.out, a.seed)
    if a.command == "stress":
        keys = checked(a.data, "reserved.json", load(a.data / "seals.json"))
        reserved = {d: set(v) for d, v in keys.items()}
        for entry in load(a.out / str(a.seed) / "candidate/history.json"):
            for d in reserved:
                reserved[d].add(entry[d]["practice"])
        print(json.dumps(stress(model, budget, reserved, transfer=a.transfer), indent=2))
    else:
        task = context(a.domain, json.load(sys.stdin)).task
        r = model.solve(a.domain, task, budget[a.domain])
        mod = rsi.DOMAINS[a.domain]
        print(json.dumps(dict(route=r.route, cost=r.cost, checks=r.checks,
                              answer=mod.render(mod.to_answer(r.answer)) if r.answer else None)))


if __name__ == "__main__":
    main()
