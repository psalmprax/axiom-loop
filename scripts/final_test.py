"""Unbiased final check: the promoted model vs the uniform baseline on fresh tasks no gate has seen."""
import json, multiprocessing, sys
from concurrent.futures import ProcessPoolExecutor
from axiom_loop.core import PairedResult
from axiom_loop.loop import _domains, solve_all, summarize

model_dir, out = sys.argv[1], sys.argv[2]
SEED = 20_000_000
report = {}
with ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("spawn")) as pool:
    for i, (name, d) in enumerate(_domains("small").items()):
        tasks = d.module.make_tasks(SEED + 7919 * i, d.n_holdout)
        base = solve_all(pool, None, "small", name, tasks)
        model = solve_all(pool, model_dir, "small", name, tasks)
        p = PairedResult.from_costs(name, [r["cost"] for r in base], [r["cost"] for r in model])
        report[name] = {"uniform": summarize(base), "model": summarize(model), "paired": p.__dict__}
        print(name, json.dumps(report[name]), flush=True)
open(out, "w").write(json.dumps(report, indent=1))
