"""Read-only inference on external observations. No access to test labels or teachers."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from ..core import IntegrityError, file_digest
from ..domains import nnps, maggrav as mag
from ..research.cohort import load
from ..solve import context
from ..synthesis import branch, scale, short
from . import adviser, campaign, egraph, equations, programs, replay


def solve(root, domain, data, mode="standard", limit=None, advice="plain"):
    if advice not in adviser.MODES or (advice != "plain" and
            (domain != "nnps" or mode not in ("tree", "hierarchical"))):
        raise ValueError("advice requires nnps tree or hierarchical mode")
    if limit is not None:
        allowed = ()
        if domain == "nnps" and mode == "tree":
            allowed = range(1, campaign.LIMIT + 1)
        elif mode == "hierarchical":
            allowed = range(1, 101) if domain == "nnps" else (31, 63)
        if type(limit) is not int or limit not in allowed:
            raise ValueError("unsupported search limit")
    task = context(domain, data).task
    pin = scale.pins(domain)
    meta = {}
    if domain == "nnps":
        with TemporaryDirectory() as work:
            exe = Path(work) / "solve"
            if mode == "standard":
                path = root / "compact.json"
                if file_digest(path) != load(root / "nnps/plan.json")["model"]:
                    raise IntegrityError("changed model")
                bank = load(path)["programs"]
                [(p, steps, _)] = list(short.predict(short.build(exe), bank, [task]))
                answer = nnps.render(nnps.to_answer(p)) if p else None
                meta["steps"] = steps
            elif mode in ("tree", "gtc", "hierarchical"):
                memory = None
                if advice == "plain":
                    library = replay.validate_library(root / "campaign")
                    tree, ops = library["tree"], library["ops"]
                else:
                    memory, ops, _ = adviser.restore(root / "campaign", pin)
                    meta["advice"] = advice
                if mode == "hierarchical":
                    order = memory.first_moves(task["feat"], advice) if memory else None
                    result = programs.solve(programs.build(exe), task, ops, limit=limit or 25, order=order)
                    p = result.pop("answer")
                    meta.update(result)
                else:
                    bank = memory.rank(task["feat"], advice) if memory else branch.route(tree, task["feat"])
                    if mode == "gtc":
                        from .neural import model, rerank
                        folder = root / "neural"
                        receipt = load(folder / "metrics.json")
                        if file_digest(folder / "model.safetensors") != receipt["weights"]:
                            raise IntegrityError("wrong network")
                        scorer = model.Scorer(model.load(folder))
                        try:
                            bank = rerank(scorer, task, bank)
                        finally:
                            scorer.close()
                    p, attempts = adviser.attempt(task, bank[:limit])
                    if memory or limit is not None:
                        meta["attempts"] = attempts
                answer = nnps.render(nnps.to_answer([*p, nnps.END])) if p else None
            else:
                raise ValueError("invalid list solver")
    elif mode in ("standard", "hierarchical"):
        # Small-grid signatures also work for arbitrary positive measurement scales.
        # Use the stress-specific scale search only on a training miss.
        p = scale.propose(task["train"])
        bound = 9 if mode == "standard" else (limit or 31)
        if p is None and mode == "hierarchical":
            library = load(root / "equations.json")["library"]
            p, code, meta = equations.search(task["train"], library, bound)
            meta["inverse"] = code
        answer = None
        if p and equations.inspect(task, p, bound):
            tree, meta["proof"] = egraph.simplify(mag.to_tree(mag.to_answer(p)), bound)
            answer = repr(tree)
    else:
        raise ValueError("invalid equation solver")
    pin.check()
    return dict(answer=answer, verified=answer is not None, mode=mode, details=meta)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("domain", choices=["nnps", "mag"])
    p.add_argument("--mode", choices=["standard", "tree", "gtc", "hierarchical"], default="standard")
    p.add_argument("--limit", type=int, help="tree attempts or hierarchical program size")
    p.add_argument("--advice", choices=adviser.MODES, default="plain")
    args = p.parse_args()
    print(json.dumps(solve(data=json.load(sys.stdin), **vars(args))))
