"""Fit the engine's tick constants (modelled microseconds) to this machine by least squares.

Runs blind and model-guided searches with cold caches, records what each did and how long it
took, and solves wall = pop*pops + expand*expands + verify[domain]*verifies + fwd0*forwards
+ fwd_tok*tokens*factor. Paste the printed constants into engine.TICKS and the VERIFY_TICKS of
each domain module.
"""
import sys
import time

import numpy as np

sys.path.insert(0, ".")
from axiom_loop import engine, model as M  # noqa: E402
from axiom_loop.domains import maggrav, nnps  # noqa: E402

rows, walls = [], []
models = [M.build(0), M.build(0, num_hidden_layers=6, intermediate_size=768)]
scorers = [M.UniformScorer()] + [M.Scorer(m, uid=f"m{i}") for i, m in enumerate(models)]
for rep in range(2):
    for mod, col in ((nnps, 2), (maggrav, 3)):
        tasks = mod.make_tasks(100 + rep, 12)
        for scorer in scorers:
            for consult, priority in ((("1",), ("L",)), (("-", "1", "d"), ("-", "L", "*", "2", "o")), (("L",), ("-", "L", "*", "2", "*", "2", "o"))):
                for t in tasks:
                    if scorer.is_model:
                        scorer.cache.clear()
                    ctx = mod.context(t)
                    t0 = time.perf_counter()
                    r = engine.search(ctx, scorer, priority, consult, 150_000)
                    walls.append((time.perf_counter() - t0) * 1e6)
                    row = [r.pops, r.expands, 0, 0, r.forwards, r.fwd_tokens * scorer.factor]
                    row[col] = r.verifies
                    rows.append(row)
A, y = np.asarray(rows, float), np.asarray(walls)
coef, *_ = np.linalg.lstsq(A, y, rcond=None)
pred = A @ coef
names = ["pop", "expand", "verify[nnps]", "verify[mag]", "fwd0", "fwd_tok"]
print({n: round(float(c), 1) for n, c in zip(names, coef)})
print("runs", len(y), "R2", round(1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum(), 4),
      "total wall s", round(y.sum() / 1e6, 1), "total modelled s", round(pred.sum() / 1e6, 1))
