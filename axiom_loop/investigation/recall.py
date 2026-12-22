"""Small online associative recall study. Never edits the served model or consumes solver tests."""

import argparse
from copy import deepcopy
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from .. import model, vocab
from ..core import IntegrityError, file_digest
from ..research.cohort import dump

D, H = 64, 128


def rms(x):
    return x * torch.rsqrt(x.square().mean(-1, keepdim=True) + 1e-8)


class Memory(nn.Module):
    """Fixed first layer after meta-training. Each episode has its own mutable second layer."""

    def __init__(self):
        super().__init__()
        self.keys = nn.Linear(D, H, bias=False)
        self.writer = nn.Sequential(nn.Linear(3 * D, D), nn.GELU(), nn.Linear(D, D + 1))
        self.gate = nn.Linear(2, 1)

    def address(self, query):
        return F.normalize(F.gelu(self.keys(query)), dim=-1)

    def write(self, w, q, v, method, basis=None):
        k = self.address(q)
        current = (k[:, None] @ w).squeeze(1)
        if method == "fixed":
            update = v - q - current
        else:
            control = self.writer(torch.cat((q, v, current), -1))
            update = control[:, -1:].sigmoid() * (v + control[:, :-1] - q - current)
        if basis is not None:
            # Remove the component along previously protected addresses.
            # Reorthogonalize to avoid amplifying roundoff on nearly locked keys.
            for _ in range(2):
                k = k - (k[:, None] @ basis.transpose(1, 2) @ basis).squeeze(1)
            k = k / k.square().sum(-1, keepdim=True).clamp_min(0.1)
        return w + k[:, :, None] * update[:, None, :]

    def read(self, w, q):
        return q + self.address(q) @ w

    def confidence(self, query, sketch):
        # A fixed-size key covariance sketch estimates familiarity before value retrieval.
        k = self.address(query)
        projected = k @ sketch
        f = torch.stack(((projected * k).sum(-1), projected.norm(dim=-1)), dim=-1)
        return self.gate(f).squeeze(-1)


def stream(rng, batch, size, keys, classes):
    ids = torch.rand(batch, len(keys), generator=rng).argsort(dim=1)[:, : size * 2]
    if ids.shape[1] != size * 2:
        raise ValueError("need distinct positive and absent keys")
    return keys[ids], torch.randint(classes, (batch, size), generator=rng)


def encode(net, domain):
    ids = [[vocab.BOS, vocab.DOMAIN[domain], vocab.ID[c]] for c in vocab.CHARS]
    return rms(net.gpt_neox(torch.tensor(ids)).last_hidden_state[:, -1])


def decode(net, tokens, allowed):
    b, n, d = tokens.shape
    # Use the same input scale as the frozen transformer's embedding table.
    embeddings = tokens.reshape(b * n, 1, d)
    return net(inputs_embeds=embeddings).logits[:, -1, allowed].reshape(b, n, -1)


def readout(mem, net, w, q, allowed, normalize=True):
    token = mem.read(w, q)
    if normalize:
        token = rms(token)
    token = token * net.gpt_neox.embed_in.weight.square().mean().sqrt()
    return decode(net, token, allowed), token


def train(mem, net, keys, steps):
    rng = torch.Generator().manual_seed(6127)
    opt = torch.optim.AdamW(mem.parameters(), lr=0.005)
    values = rms(net.embed_out.weight[vocab.NNPS_IDS])
    for step in range(steps):
        n = (4, 8, 12)[step % 3]
        q, labels = stream(rng, 24, n, keys, len(values))
        w = torch.zeros(len(q), H, D)
        for i in range(n):
            w = mem.write(w, q[:, i], values[labels[:, i]], "learned")
        logits, _ = readout(mem, net, w, q[:, :n], vocab.NNPS_IDS)
        loss = F.cross_entropy(12 * logits.flatten(0, 1), labels.flatten())
        k = mem.address(q[:, :n])
        gate = mem.confidence(q, k.transpose(1, 2) @ k)
        target = (torch.arange(2 * n) < n).float().expand_as(gate)
        loss = loss + F.binary_cross_entropy_with_logits(gate, target)
        opt.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(mem.parameters(), 1.0, error_if_nonfinite=True)
        opt.step()
    mem.eval().requires_grad_(False)


@torch.no_grad()
def trial(mem, net, keys, allowed, seed, n=12, batch=64):
    rng = torch.Generator().manual_seed(seed)
    q, labels = stream(rng, batch, n, keys, len(allowed))
    values = rms(net.embed_out.weight[allowed])
    support = q[:, :n]
    k = mem.address(support)
    confidence = mem.confidence(q, k.transpose(1, 2) @ k).sigmoid()
    known = confidence[:, :n] >= 0.5
    target = (torch.arange(n * 2) < n).float()
    out = {
        "n": labels.numel(),
        "gate_true": int(known.sum()),
        "gate_false": int((confidence[:, n:] >= 0.5).sum()),
        "gate_brier": float((confidence - target).square().mean()),
        "methods": {},
    }
    # Explicit table stores full keys and labels. It abstains for missing keys.
    lookups = [
        {tuple(x.tolist()): int(y) for x, y in zip(xs, ys, strict=True)}
        for xs, ys in zip(support, labels, strict=True)
    ]
    out["exact"] = sum(
        table.get(tuple(x.tolist())) == int(y)
        for table, xs, ys in zip(lookups, support, labels, strict=True)
        for x, y in zip(xs, ys, strict=True)
    )
    for method in ("empty", "fixed", "learned", "protected", "replay", "distill", "unscaled"):
        w = torch.zeros(batch, H, D)
        basis = None
        start = perf_counter()
        if method != "empty":
            for i in range(n):
                w = mem.write(w, support[:, i], values[labels[:, i]], method, basis)
                if i + 1 == n // 2:
                    first = support[:, : i + 1]
                    initial, _ = readout(mem, net, w, first, allowed)
                    if method == "protected":
                        basis = torch.linalg.qr(
                            k[:, : i + 1].transpose(1, 2), mode="reduced"
                        ).Q.transpose(1, 2)
            if method in ("replay", "distill"):
                pseudo = (12 * initial).softmax(-1) @ values
                for i in range(n // 2):
                    v = values[labels[:, i]] if method == "replay" else pseudo[:, i]
                    w = mem.write(w, support[:, i], v, method)
        logits, token = readout(mem, net, w, support, allowed, method != "unscaled")
        correct = logits.argmax(-1) == labels
        stats = {
            "correct": int(correct.sum()),
            "first_half": int(correct[:, : n // 2].sum()),
            "elapsed": perf_counter() - start,
        }
        if method != "empty":
            stats["lost"] = int(
                ((initial.argmax(-1) == labels[:, : n // 2]) & ~correct[:, : n // 2]).sum()
            )
        if method == "learned":
            stats["gated_correct"] = int((correct & known).sum())
            stats["address_overlap"] = float((k[:, 0] * k[:, 1]).sum(-1).mean())
            stats["scale_drift"] = float((rms(10 * token) - rms(token)).abs().max())
            stats["token_rms"] = float(token.square().mean().sqrt())
            sample = token[0].clone()
        if not torch.isfinite(logits).all():
            raise IntegrityError("nonfinite memory read")
        out["methods"][method] = stats
    return out, sample


@torch.no_grad()
def native_check(net, samples):
    """Replay continuous vectors via unused IDs on an isolated model copy."""
    clone = deepcopy(net)
    ids = list(range(len(vocab.TOKENS), len(vocab.TOKENS) + len(samples)))
    if ids[-1] >= vocab.VOCAB or clone.config.tie_word_embeddings:
        raise ValueError("need unused independent embedding rows")
    clone.gpt_neox.embed_in.weight[ids] = samples
    reference = net(inputs_embeds=samples[:, None, :]).logits[:, 0]
    native = model.Scorer(clone)
    try:
        actual = torch.tensor(np.stack([native.logits([i]) for i in ids]))
    finally:
        native.close()
    if not torch.allclose(actual, reference, atol=2e-5, rtol=2e-5):
        raise IntegrityError("native memory-token disagreement")
    return {
        "vectors": len(ids),
        "logits": actual.numel(),
        "max_error": float((actual - reference).abs().max()),
        "library": file_digest(Path(model._gtc_paths()[1])),
    }


def run(dest, steps=320):
    if dest.exists() or steps < 1:
        raise ValueError("new destination and positive steps required")
    torch.set_num_threads(1)
    net = model.build(32561, hidden_size=D, intermediate_size=128, num_hidden_layers=1)
    before = deepcopy(net.state_dict())
    mem = Memory()
    keys = encode(net, "nnps")
    start = perf_counter()
    train(mem, net, keys[:47], steps)
    report = {
        "steps": steps,
        "training_seconds": perf_counter() - start,
        "state_bytes": 4 * H * D,
        "sketch_bytes": 4 * H * H,
        "trainable": sum(p.numel() for p in mem.parameters()),
        "trials": {},
    }
    for domain, allowed in (
        ("nnps", vocab.NNPS_IDS),
        ("mag", vocab.MAG_IDS),
        ("apedp", vocab.APEDP_IDS),
    ):
        held = encode(net, domain)[47:]
        report["trials"][domain] = {}
        for n in (4, 12, 24):
            rows = []
            for seed in (1113, 9718, 4501):
                row, sample = trial(mem, net, held, allowed, seed, n)
                rows.append(row)
            report["trials"][domain][n] = rows
            if domain == "nnps" and n == 24:
                report["native"] = native_check(net, sample)
    if any(not torch.equal(p, before[k]) for k, p in net.state_dict().items()):
        raise IntegrityError("backbone changed")
    dump(dest, report)
    return report["native"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    print(run(parser.parse_args().dest))
