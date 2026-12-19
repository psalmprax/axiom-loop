"""Apply the experimental models to user-supplied JSON. Never writes to a model."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from .. import rsi
from ..core import IntegrityError, file_digest
from ..research import verify
from ..research.cohort import load
from ..solve import context
from . import branch, challenge, operators, scale, short


def solve(root, domain, data, mode="standard"):
    task = context(domain, data).task
    mod = rsi.DOMAINS[domain]
    if mode not in ("standard", "conditional", "recursive") or (domain == "mag" and mode == "conditional"):
        raise ValueError("unknown mode for domain")
    pin = scale.pins(domain)
    meta = {}
    if domain == "nnps":
        with TemporaryDirectory() as work:
            exe = Path(work) / "solver"
            if mode == "recursive":
                answer, meta = challenge.population(challenge.build(exe), task,
                                                    load(root / "model.json")["operators"], seed=17)
            else:
                if mode == "conditional":
                    policy = load(root / "policy.json")
                    library = branch.route(policy["tree"], task["feat"])
                    if len(library) > policy["size"]:
                        raise IntegrityError("changed conditional budget")
                else:
                    path = root / "weighted.json"
                    plan = load(root / "weighted/plan.json")
                    if file_digest(path) != plan["model"] or plan["judge"] != pin.commit:
                        raise IntegrityError("model or judge changed")
                    library = load(path)["programs"]
                [(answer, work_count, _)] = list(short.predict(short.build(exe), library, [task],
                                                               fallback=mode == "standard"))
                meta = {"steps": work_count}
    elif mode == "recursive":
        answer, code, meta = operators.search(task)
        meta["contexts"] = code
    else:
        answer = scale.propose(task["train"])
        if answer and not verify.checker("mag", task)(answer):
            answer = None
    if answer and not (verify.checker(domain, task, mode=="recursive")(answer)
                       and verify.replay(domain, task, answer)):
        raise IntegrityError("solver disagreement")
    pin.check()
    return dict(answer=mod.render(mod.to_answer(answer)) if answer else None,
                mode=mode, verified=bool(answer), details=meta)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("domain", choices=rsi.DOMAINS)
    p.add_argument("--mode", choices=["standard", "conditional", "recursive"], default="standard")
    args = p.parse_args()
    print(json.dumps(solve(args.root, args.domain, json.load(sys.stdin), args.mode)))
