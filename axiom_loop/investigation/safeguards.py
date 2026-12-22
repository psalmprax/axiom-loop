"""Fresh associative episodes to probe open-set reads, corrections and collateral damage."""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from scipy.special import erf, expit

from ..core import IntegrityError
from ..research.cohort import dump
from . import recall as r

SEEDS = (31951, 60533, 19761)


def span(k):
    return torch.linalg.qr(k.transpose(1, 2), mode="reduced").Q.transpose(1, 2)


def accepts(k, basis):
    return (k @ basis.transpose(1, 2)).square().sum(-1) >= 0.9999


def check_edit(mem, prior, q, v, basis, proposed):
    """Independent double-precision replay of one learned edit, given trusted inputs."""

    def array(t):
        return t.detach().numpy().astype(np.float64)

    def linear(x, layer):
        return x @ array(layer.weight).T + (array(layer.bias) if layer.bias is not None else 0)

    def gelu(x):
        return x * 0.5 * (1 + erf(x / np.sqrt(2.0)))

    old, query, target, new = map(array, (prior, q, v, proposed))
    if new.shape != old.shape or not np.isfinite(new).all():
        raise IntegrityError("invalid state")
    k = gelu(linear(query, mem.keys))
    k /= np.maximum(1e-12, np.linalg.norm(k, axis=-1, keepdims=True))
    current = np.einsum("bi,bij->bj", k, old)
    h = gelu(linear(np.concatenate([query, target, current], axis=-1), mem.writer[0]))
    out = linear(h, mem.writer[2])
    delta = expit(out[:, -1:]) * (target + out[:, :-1] - query - current)
    if basis is not None:
        b = array(basis)
        if not np.allclose(b @ b.transpose(0, 2, 1), np.eye(b.shape[1]), atol=2e-6):
            raise IntegrityError("invalid protected basis")
        if np.max(np.abs(b @ (new - old))) > 2e-5:
            raise IntegrityError("protected response drift")
        for _ in range(2):
            k -= np.einsum("bi,bji,bjk->bk", k, b, b)
        k /= np.maximum(0.1, (k * k).sum(-1, keepdims=True))
    reference = old + np.einsum("bi,bj->bij", k, delta)
    error = np.max(np.abs(reference - new))
    if not np.isfinite(error) or error > 2e-5:
        raise IntegrityError("bad update")
    return float(error)


@torch.no_grad()
def probe(mem, net, keys, seed, batch=64, n=24):
    ids = r.vocab.NNPS_IDS
    values = r.rms(net.embed_out.weight[ids])
    rng = torch.Generator().manual_seed(seed)
    q, labels = r.stream(rng, batch, n, keys, len(ids))
    seen = q[:, :n]
    k = mem.address(seen)
    basis = span(k)
    half = span(k[:, : n // 2])
    sketch = k.transpose(1, 2) @ k
    normal = torch.randn(q.shape, generator=rng)
    gates = {}
    for sigma in (0.0, 0.05, 0.2):
        test = q + sigma * normal
        cosine = r.F.normalize(test, dim=-1) @ r.F.normalize(seen, dim=-1).transpose(1, 2)
        score, index = cosine.max(-1)
        nearest = score >= 0.90
        gates[str(sigma)] = {
            "nearest": {
                "known": int(nearest[:, :n].sum()),
                "absent": int(nearest[:, n:].sum()),
                "correct": int((nearest[:, :n] & (labels.gather(1, index[:, :n]) == labels)).sum()),
            }
        }
        for name, mask in (
            ("span", accepts(mem.address(test), basis)),
            ("trained", mem.confidence(test, sketch) >= 0),
        ):
            gates[str(sigma)][name] = {"known": int(mask[:, :n].sum()), "absent": int(mask[:, n:].sum())}

    # Repeat the very same characters under a different domain. Every key is now absent.
    cross_domain = {}
    for domain in ("mag", "apedp"):
        other_keys = r.encode(net, domain)[47:]
        if len(other_keys) != len(keys):
            raise ValueError("domain alphabets differ")
        same_draw = torch.Generator().manual_seed(seed)
        cross, _ = r.stream(same_draw, batch, n, other_keys, len(ids))
        other = cross[:, :n]
        scores = r.F.normalize(other, dim=-1) @ r.F.normalize(seen, dim=-1).transpose(1, 2)
        cross_domain[domain] = {
            "absent": batch * n,
            "nearest": int((scores.amax(-1) >= 0.90).sum()),
            "span": int(accepts(mem.address(other), basis).sum()),
            "trained": int((mem.confidence(other, sketch) >= 0).sum()),
        }

    w = torch.zeros(batch, r.H, r.D)
    for i in range(n):
        w = mem.write(w, seen[:, i], values[labels[:, i]], "learned", half if i >= n // 2 else None)
    before = r.readout(mem, net, w, seen, ids)[0].argmax(-1)
    target = (labels[:, 0] + 1) % len(ids)
    edits = {}
    for mode, protected in (("free", None), ("locked", half), ("selective", span(k[:, 1:]))):
        new = mem.write(w, seen[:, 0], values[target], "learned", protected)
        error = check_edit(mem, w, seen[:, 0], values[target], protected, new)
        after = r.readout(mem, net, new, seen, ids)[0].argmax(-1)
        good = before[:, 1:] == labels[:, 1:]
        changed = before[:, 1:] != after[:, 1:]
        edits[mode] = {
            "correct": int((after[:, 0] == target).sum()),
            "changes": int(changed.sum()),
            "losses": int((good & changed).sum()),
            "max_error": error,
        }
    return {
        "seed": seed,
        "batch": batch,
        "size": n,
        "gates": gates,
        "cross_domain": cross_domain,
        "edits": edits,
        "initially_correct": int((before[:, 0] == labels[:, 0]).sum()),
        "other_correct": int((before[:, 1:] == labels[:, 1:]).sum()),
    }


def run(dest):
    if dest.exists():
        raise ValueError("use new destination")
    torch.set_num_threads(1)
    net = r.model.build(32561, hidden_size=r.D, intermediate_size=128, num_hidden_layers=1)
    mem = r.Memory()
    keys = r.encode(net, "nnps")
    r.train(mem, net, keys[:47], 320)
    rows = [probe(mem, net, keys[47:], seed) for seed in SEEDS]
    dump(
        dest, {"rows": rows, "basis_bytes": 24 * r.H * 4, "threshold": 0.9999, "cosine_threshold": 0.90}
    )
    for section in ("gates", "edits"):
        for name in rows[0][section]:
            if section == "edits":
                print(
                    name,
                    sum(
                        (
                            Counter({k: v for k, v in row[section][name].items() if k != "max_error"})
                            for row in rows
                        ),
                        Counter(),
                    ),
                )
            else:
                print(name, [row[section][name] for row in rows])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    run(parser.parse_args().dest)
