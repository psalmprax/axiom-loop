"""Optional AXIOM-GTC reranker trained exclusively on the campaign's demonstration stream."""
import argparse
from pathlib import Path

import numpy as np

from .. import model, vocab
from ..core import IntegrityError, Ledger, file_digest
from ..domains import nnps
from ..research import verify
from ..research.cohort import dump, load
from ..synthesis.branch import route
from .campaign import pointer


def rerank(scorer, task, candidates):
    ids = vocab.bag_prompt_ids("nnps", nnps.prompt_text(task))
    # Token evidence breaks close ties in the empirical order.
    logp = np.log(np.maximum(1e-12, scorer.dist(ids, vocab.NNPS_IDS)))
    scored = [(np.mean(logp[p])-.55*np.log(i+1), i, p) for i, p in enumerate(candidates)]
    return [p for _, _, p in sorted(scored, key=lambda a: (-a[0], a[1]))]


def trial(folder, dest, steps=260, seed=7901281, n=2000):
    if dest.exists() or min(steps, n) < 1:
        raise ValueError("use new directory and positive counts")
    receipt = load(folder / "result.json")
    ledger = Ledger(folder / "history.jsonl")
    if ledger.verify() != receipt["ledger"] or file_digest(folder / "library.json") != receipt["library"]:
        raise IntegrityError("changed campaign")
    records = ledger.records()
    sequences, used = [], set()
    for i, event in enumerate(records, 1):
        path = pointer(folder, i)
        if file_digest(path) != event["payload"]["file"]:
            raise IntegrityError("changed examples")
        checkpoint = load(path)
        used.update(checkpoint["keys"])
        for f, p in checkpoint["new"]:
            sequences.extend(vocab.bag_sequence("nnps", "".join(map(str, f)), vocab.NNPS_IDS[k]) for k in p)
    net = model.build(seed, hidden_size=64, intermediate_size=128, num_hidden_layers=2)
    net, loss = model.train(net, sequences, steps=steps, seed=seed, batch=48)
    tree = load(folder / "library.json")["tree"]
    scorer = model.Scorer(net)
    totals = {k: dict(correct=0, attempts=0, solved=0) for k in ("plain", "gtc")}
    try:
        for t in nnps.make_tasks(seed+7, n):
            if nnps.key(t) in used:
                raise IntegrityError("repeated demonstration")
            used.add(nnps.key(t))
            bank = route(tree, t["feat"])
            for name, candidates in (("plain", bank), ("gtc", rerank(scorer, t, bank))):
                for p in candidates:
                    totals[name]["attempts"] += 1
                    if nnps.verify(t, p):
                        if not verify.replay("nnps", t, [*p, nnps.END]):
                            raise IntegrityError("proposal disagreement")
                        totals[name]["solved"] += 1
                        totals[name]["correct"] += nnps.truth(t, [*p, nnps.END])
                        break
    finally:
        scorer.close()
    model.save(net, dest)
    result = dict(seed=seed, n=n, loss=loss, steps=steps, forwards=scorer.forwards, totals=totals,
                  source=receipt["library"], weights=file_digest(dest / "model.safetensors"),
                  engine=file_digest(Path(model._gtc_paths()[1])))
    dump(dest / "metrics.json", result)
    print(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--steps", type=int, default=260)
    trial(**vars(p.parse_args()))
