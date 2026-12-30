"""Audit exact rule reuse and summarize the two QDC4 panel outputs."""
from collections import Counter
import json
from pathlib import Path
import sys
from axiom_loop.geometry.charts import Certificate, anf_baseline, verify
from axiom_loop.geometry.transfer import RuleAtlas


def transfer():
    atlas = RuleAtlas()
    # Admit a binary product over three inputs, with one spectator.
    atlas.add(Certificate(3, ((2, 4),), (16,)), (0x88,))
    source = atlas.to_dict()
    carry = sum((x.bit_count() >= 2) << x for x in range(8))
    # Three sensors, with sensor 2 active-low, and an odd parity output.
    sensor = sum(((x ^ 4).bit_count() >= 2) << x for x in range(8))
    parity = sum(((x ^ 4).bit_count() % 2) << x for x in range(8))
    rows = []
    for name, target in [("adder", (carry,)), ("sensor", (sensor, parity))]:
        model = RuleAtlas.from_dict(source)
        rule = model.lookup(3, target)
        baseline = anf_baseline(3, target)
        if not rule or not verify(rule, target) or not verify(baseline, target):
            raise ValueError("rule did not replay")
        if rule.and_count >= baseline.and_count:
            raise ValueError("no strict saving")
        for i in range(len(target)):
            outputs = list(rule.outputs)
            outputs[i] ^= 1
            if verify(Certificate(3, rule.gates, tuple(outputs)), target):
                raise ValueError("corrupt certificate accepted")
        model.add(rule, target)
        source = model.to_dict()
        rows.append(dict(task=name, target=target, verified_inputs=8,
                         baseline_ands=baseline.and_count, rule=rule.to_dict()))
    return rows


def gate(budget):
    from apedp_dyn.omega_qdc_symbolic import verify_symbolic
    costs = {}
    elapsed = {}
    trials = budget["rows"]
    if [r["seed"] for r in trials] != [0, 917, 2281]:
        raise ValueError("unexpected panel")
    for trial in trials:
        arms = trial["arms"]
        if set(arms) != {"greedy", "largest", "random", "uniform", "adaptive"}:
            raise ValueError("missing comparator")
        inputs = [r["problem"] for r in arms["adaptive"]["rows"]]
        for name, arm in arms.items():
            if len(inputs) != 24 or inputs != [r["problem"] for r in arm["rows"]]:
                raise ValueError("unmatched tasks")
            for row in arm["rows"]:
                c = row["selected"]
                proof = verify_symbolic(row["problem"], c["width"], c["gates"])
                if proof != c["certificate"]:
                    raise ValueError("bad symbolic receipt")
                costs[name] = costs.get(name, 0) + proof["ccx"] + proof["ccz"]
            cpu = arm["total_cpu_ns"]
            if cpu != sum(arm[k+"_cpu_ns"] for k in ("baseline", "training", "search")):
                raise ValueError("CPU accounting")
            elapsed[name] = elapsed.get(name, 0) + cpu + arm["replay_cpu_ns"]
    best = min((n for n in arms if n != "adaptive"), key=costs.get)
    return dict(verified_candidates=360, charge_including_replay_ns=elapsed,
                ccx_plus_ccz=costs, best_fixed=best,
                cheaper_and_within_best_fixed_cpu=(costs["adaptive"] < costs[best]
                                                   and elapsed["adaptive"] <= elapsed[best]),
                scope="observed panel only, no automatic policy promotion")


def summarize(portfolio, budget):
    from axiom_loop.research.omega_qdc_r4 import replay_portfolio
    fields = ("t", "cx", "gates", "depth")
    def metrics(record):
        return tuple(record[k] for k in fields)
    engines = ("internal", "qiskit", "tket", "pyzx")
    totals = {name: [0]*4 for name in (*engines, "unified")}
    wins = Counter()
    for case in portfolio:
        receipt = case["receipt"]
        replay_portfolio(receipt)
        rows = receipt["candidates"]
        scores = {}
        for name in engines:
            scores[name] = min(metrics(c["resources"]) for c in rows
                               if c["engine"].split(":")[0] == name)
        scores["unified"] = metrics(receipt["selected"]["resources"])
        wins[receipt["selected"]["engine"].split(":")[0]] += 1
        for key, row in scores.items():
            totals[key] = [x+y for x, y in zip(totals[key], row)]
    return dict(cases=len(portfolio), metrics=fields, totals=totals, chosen=wins,
                cpu_panel={k:v for k,v in budget.items() if k != "rows"},
                replay_gate=gate(budget), bounded_transfer=transfer())


if __name__ == "__main__":
    print(json.dumps(summarize(*(json.loads(Path(p).read_text()) for p in sys.argv[1:])),
                     indent=2))
