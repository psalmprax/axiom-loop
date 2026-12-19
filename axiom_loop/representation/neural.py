"""Low-rank layers in a trained model, end to end (the acceptance target of workstream W07).

Operation counts say a rank-r factor of an m x n weight is cheaper when r (m + n) < m n.
Whether that helps a real model depends on how much rank its trained weights can lose
before its predictions change. `sweep` measures all three quantities the target names on
one trained NeoX checkpoint: forward time, agreement of predictions with the original
model, and the change in negative log-likelihood. Timings are PyTorch on one CPU thread,
not the native AXIOM-GTC engine.
"""
import copy
import statistics
import time

from .. import vocab

TARGET = dict(speedup=1.25, agreement=0.98, nll_increase=0.005)


def sequences(pool, limit=512):
    """Training sequences of a run's pool: the prompts this model is used on, with their answers."""
    rows = [vocab.sequence(d, e["prompt"], e["answer"]) for d in ("nnps", "mag") for e in pool[d].values()]
    step = max(1, len(rows) // limit)
    return rows[::step][:limit]


def batch(rows):
    import torch
    width = max(map(len, rows))
    ids = torch.full((len(rows), width), vocab.PAD)
    mask = torch.zeros((len(rows), width), dtype=torch.long)
    labels = torch.full((len(rows), width), -100)
    for i, r in enumerate(rows):
        ids[i, :len(r)] = torch.tensor(r)
        mask[i, :len(r)] = 1
        sep = next(j for j, t in enumerate(r) if t in (vocab.SEP, vocab.BAG))
        labels[i, sep + 1:len(r)] = torch.tensor(r[sep + 1:])
    return ids, mask, labels


def score(model, ids, mask, labels):
    """Mean negative log-likelihood of the answer tokens, and the predicted token at each of them."""
    import torch
    with torch.no_grad():
        logits = model(input_ids=ids, attention_mask=mask).logits[:, :-1]
    target = labels[:, 1:]
    keep = target != -100
    loss = torch.nn.functional.cross_entropy(logits[keep], target[keep])
    return float(loss), logits[keep].argmax(-1)


def compress(model, tol, smallest=32):
    """A copy of the model with every large linear layer replaced by its cheapest low-rank form within tol."""
    import torch
    out = copy.deepcopy(model)
    before = after = replaced = 0
    for module in list(out.modules()):
        for name, child in list(module.named_children()):
            if not isinstance(child, torch.nn.Linear) or min(child.weight.shape) < smallest:
                continue
            rows, columns = child.weight.shape
            u, s, vt = torch.linalg.svd(child.weight.double(), full_matrices=False)
            tail = torch.sqrt(torch.flip(torch.cumsum(torch.flip(s ** 2, [0]), 0), [0]))
            rank = int((tail > tol * tail[0]).sum())
            before += rows * columns
            if rank == 0 or rank * (rows + columns) >= rows * columns:
                after += rows * columns
                continue
            first = torch.nn.Linear(columns, rank, bias=False)
            second = torch.nn.Linear(rank, rows, bias=child.bias is not None)
            first.weight.data = vt[:rank].to(child.weight.dtype)
            second.weight.data = (u[:, :rank] * s[:rank]).to(child.weight.dtype)
            if child.bias is not None:
                second.bias.data = child.bias.data.clone()
            setattr(module, name, torch.nn.Sequential(first, second))
            after += rank * (rows + columns)
            replaced += 1
    return out.eval().requires_grad_(False), dict(layers_replaced=replaced, weights_before=before, weights_after=after)


def ranks(model, tol=0.1, smallest=32):
    """For each large linear layer: its shape and the rank it needs to stay within tol (Frobenius, relative)."""
    import torch
    out = []
    for name, module in model.named_modules():
        if isinstance(module, torch.nn.Linear) and min(module.weight.shape) >= smallest:
            s = torch.linalg.svdvals(module.weight.double())
            tail = torch.sqrt(torch.flip(torch.cumsum(torch.flip(s ** 2, [0]), 0), [0]))
            rows, columns = module.weight.shape
            rank = int((tail > tol * tail[0]).sum())
            out.append(dict(layer=name, shape=[rows, columns], rank=rank, full=min(rows, columns),
                            cheaper=rank * (rows + columns) < rows * columns))
    return out


def forward_seconds(models, ids, mask, repeats=9):
    """Median forward time of each model, measured in turns so that drift affects all alike."""
    import torch
    torch.set_num_threads(1)
    times = [[] for _ in models]
    with torch.no_grad():
        for _ in range(repeats + 1):
            for i, model in enumerate(models):
                start = time.perf_counter()
                model(input_ids=ids, attention_mask=mask)
                times[i].append(time.perf_counter() - start)
    return [statistics.median(t[1:]) for t in times]


def sweep(model, rows, tolerances=(0.05, 0.1, 0.2, 0.3, 0.4, 0.5)):
    """For each tolerance: weights kept, speedup, agreement with the original model and loss increase."""
    ids, mask, labels = batch(rows)
    base_loss, base_tokens = score(model, ids, mask, labels)
    out = []
    for tol in tolerances:
        small, stats = compress(model, tol)
        loss, tokens = score(small, ids, mask, labels)
        slow, fast = forward_seconds([model, small], ids, mask)
        row = dict(tolerance=tol, **stats, speedup=slow / fast, agreement=float((tokens == base_tokens).float().mean()),
                   nll_increase=loss - base_loss)
        row["meets_target"] = bool(row["speedup"] >= TARGET["speedup"] and row["agreement"] >= TARGET["agreement"]
                                   and row["nll_increase"] <= TARGET["nll_increase"])
        out.append(row)
    return dict(target=TARGET, sequences=len(rows), answer_tokens=int((labels[:, 1:] != -100).sum()),
                baseline_nll=base_loss, rows=out, met=any(r["meets_target"] for r in out))
