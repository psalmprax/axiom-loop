"""Check the long-program traces and equation certificates independently of search."""
import argparse
from pathlib import Path
import random

from ..core import digest, Ledger, file_digest
from ..domains import nnps, maggrav as mag
from ..research import verify
from ..research.cohort import load
from ..synthesis.audit import check
from ..synthesis.recheck import check_operator, recheck
from ..synthesis.evolve import expand
from . import campaign, equations, hard, programs, egraph


def validate_library(folder):
    receipt = load(folder / "result.json")
    ledger = Ledger(folder / "history.jsonl")
    check(ledger.verify() == receipt["ledger"], "ledger changed")
    records = ledger.records()
    check(len(records) == receipt["rounds"], "invalid round count")
    for i, record in enumerate(records, 1):
        info = record["payload"]
        checkpoint = campaign.pointer(folder, i)
        check(info["file"] == file_digest(checkpoint) and info["round"] == i, "checkpoint changed")
        state = load(checkpoint)
        check(digest(state["tree"]) == info["tree"], "tree changed")
        check(not any(campaign.bucket(p) for _, p in state["new"]), "held-out program in training")
        if i > 1 and not info["adopted"]:
            check(info["tree"] == records[i-2]["payload"]["tree"], "rejected update published")
    check(file_digest(folder / "library.json") == receipt["library"], "library changed")
    model = load(folder / "library.json")
    check(model["tree"] == state["tree"] and model["ops"] == state["ops"], "wrong final model")
    check(model["graph"] == campaign.graph(model["tree"], model["ops"]), "bad dependency graph")
    return model


def walk(proof, inputs, ops):
    if "op" in proof:
        code = list(expand(ops, (proof["op"],)))
        outputs = [verify.execute(code, x) for x in inputs]
    else:
        left, middle = walk(proof["left"], inputs, ops)
        right, outputs = walk(proof["right"], middle, ops)
        code = left+right
    check(proof["state"] == digest(outputs), "intermediate state changed")
    return code, outputs


def check_programs(base, tasks, report, ops):
    rng = random.Random(base["seed"]+519)
    cases = [(25, t, r["answer"]) for t, r in zip(tasks[:base["n"]], base["domains"]["nnps"]["rows"],
                                                 strict=True)]
    for length in (50, 100):
        cases.extend((length, programs.long_task(rng, length), None)
                     for _ in range(report["summary"][str(length)]["n"]))
    check(digest(cases) == report["cases"], "long tasks changed")
    for (length, t, prior), row in zip(cases, report["rows"], strict=True):
        check(row["length"] == length and row["key"] == nnps.key(t), "wrong program")
        if prior:
            check(prior[:-1] == row["passive"], "overwrote prior")
        tests = [t, *row["teaching"]]
        for extra in tests[1:]:
            check(nnps.verify(extra, t["hidden"]["prog"]), "invalid counterexample")
        for p, examples, label in ((row["passive"], [t], "passive_correct"),
                                   (row["answer"], tests, "active_correct")):
            check(p is None or programs.checked(p, examples, length), "incorrect answer")
            check(bool(p and nnps.truth(t, [*p, nnps.END])) == row[label], "changed test result")
        if row["answer"]:
            p, ys = walk(row["proof"], [x for ex in tests for x in ex["ins"]], ops)
            check(p == row["answer"] and ys == [y for ex in tests for y in ex["outs"]], "trace mismatch")
        else:
            check(row["proof"] is None, "unexpected proof")
    for k, s in report["summary"].items():
        rows = [r for r in report["rows"] if r["length"] == int(k)]
        for field in ("prior", "passive", "passive_correct", "answer", "active_correct"):
            check(sum(bool(r[field]) for r in rows) == s[field], "bad long count")
    return len(cases)


def check_laws(base, tasks, report):
    laws = tasks[base["n"]:]
    count = len(report["rows"])-len(laws)
    laws.extend(equations.large(random.Random(base["seed"]+888), count))
    check(digest(laws) == report["tasks"], "wrong equation tasks")
    good = 0
    for i, (t, r) in enumerate(zip(laws, report["rows"], strict=True)):
        check(r["key"] == mag.key(t) and r["limit"] == (31 if i < base["n"] else 63), "wrong law")
        prior = base["domains"]["mag"]["rows"][i]["answer"] if i < base["n"] else None
        check(r["previous"] == bool(prior), "wrong provenance")
        if prior:
            check(r["uncompressed"] == prior, "wrong prior answer")
        if r["answer"]:
            a = mag.to_tree(mag.to_answer(r["uncompressed"]))
            b = mag.to_tree(mag.to_answer(r["answer"]))
            if r["inverse"]:
                check_operator(r["uncompressed"], r["inverse"])
            check(egraph.equivalent(a, b) and equations.inspect(t, r["answer"], r["limit"]), "invalid law")
        check(bool(r["answer"] and mag.truth(t, r["answer"])) == r["correct"], "hidden verdict changed")
        good += r["correct"]
    return len(laws), good


def audit(folder, campaign_folder=None):
    base = load(folder / "base.json")
    recheck(base)
    tasks = hard.original(base)
    if campaign_folder:
        model = validate_library(campaign_folder)
    else:
        model = load(folder / "operators.json")
    report = load(folder / "hard.json")
    check(file_digest(folder / "base.json") == report["base"], "wrong baseline")
    n = check_programs(base, tasks, report, model["ops"])
    m, good = check_laws(base, tasks, load(folder / "equations.json"))
    return dict(programs=n, equations=m, correct_equations=good)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--campaign-folder", type=Path)
    print(audit(**vars(p.parse_args())))
