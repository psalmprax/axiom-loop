"""Low-rank layers in a trained model, end to end (the acceptance target of workstream W07).

Operation counts say a rank-r factor of an m x n weight is cheaper when r (m + n) < m n.
Whether that helps a real model depends on how much rank its trained weights can lose
before its predictions change. `sweep` measures all three quantities the target names on
one trained NeoX checkpoint: forward time, agreement of predictions with the original
model, and the change in negative log-likelihood. `fixed_ranks` does the same with one
rank for every layer inside the blocks and the output layer left alone, with and without
a short retraining against the original model's outputs; `eight_bit` does it for 8-bit
weights at several batch sizes. Those timings are PyTorch on one CPU thread.
`native_precision` measures the AXIOM-GTC engine itself at 32, 16 and 8 bits, one sequence
per call, which is how the loop uses it.
"""
import copy
import statistics
import time

import numpy as np

from .. import vocab

TARGET = dict(speedup=1.25, agreement=0.98, nll_increase=0.005)


def sequences(pool, limit=512):
    """Training sequences of a run's pool: the prompts this model is used on, with their answers."""
    rows = [vocab.sequence(d, e["prompt"], e["answer"]) for d in ("nnps", "mag") for e in pool[d].values()]
    step = max(1, len(rows) // limit)
    return rows[::step][:limit]


def others(pool, rows):
    """The pool's sequences that are not among `rows`: material for retraining that the scoring never sees."""
    held = set(map(tuple, rows))
    return [r for r in (vocab.sequence(d, e["prompt"], e["answer"]) for d in ("nnps", "mag") for e in pool[d].values())
            if tuple(r) not in held]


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


def compress(model, tol, smallest=32, rank=None, protect=()):
    """A copy of the model with large linear layers replaced by low-rank factors.

    By default every layer gets the cheapest rank that keeps its weights within `tol`
    (Frobenius, relative). With `rank`, every layer not named in `protect` gets that rank."""
    import torch
    out = copy.deepcopy(model)
    before = after = replaced = 0
    for module in list(out.modules()):
        for name, child in list(module.named_children()):
            if not isinstance(child, torch.nn.Linear) or min(child.weight.shape) < smallest:
                continue
            rows, columns = child.weight.shape
            u, s, vt = torch.linalg.svd(child.weight.detach().double(), full_matrices=False)
            before += rows * columns
            if rank is None:
                tail = torch.sqrt(torch.flip(torch.cumsum(torch.flip(s ** 2, [0]), 0), [0]))
                rank_here = int((tail > tol * tail[0]).sum())
            else:
                rank_here = 0 if name in protect else rank
            if rank_here == 0 or rank_here * (rows + columns) >= rows * columns:
                after += rows * columns
                continue
            first = torch.nn.Linear(columns, rank_here, bias=False)
            second = torch.nn.Linear(rank_here, rows, bias=child.bias is not None)
            first.weight.data = (vt[:rank_here] * s[:rank_here, None].sqrt()).to(child.weight.dtype)
            second.weight.data = (u[:, :rank_here] * s[:rank_here].sqrt()).to(child.weight.dtype)
            if child.bias is not None:
                second.bias.data = child.bias.data.clone()
            setattr(module, name, torch.nn.Sequential(first, second))
            after += rank_here * (rows + columns)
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
    """Forward times of each model, one list per model, taken in turns so that drift affects all alike."""
    import torch
    torch.set_num_threads(1)
    times = [[] for _ in models]
    with torch.no_grad():
        for _ in range(repeats + 1):
            for i, model in enumerate(models):
                start = time.perf_counter()
                model(input_ids=ids, attention_mask=mask)
                times[i].append(time.perf_counter() - start)
    return [t[1:] for t in times]                        # the first turn warms up


def paired(slow, fast):
    """Speed of `fast` against `slow` from times taken in turns: the median ratio and its range over the turns.

    One turn's ratio moves by tens of percent on a shared machine, so the range is part of the result."""
    ratios = sorted(a / b for a, b in zip(slow, fast))
    return dict(speedup=statistics.median(ratios), speedup_range=[ratios[0], ratios[-1]])


def _meets(row):
    """Against the target. It asks for a sustained speed, so the slowest turn has to reach it, not the median."""
    return bool(row["speedup_range"][0] >= TARGET["speedup"] and row["agreement"] >= TARGET["agreement"]
                and row["nll_increase"] <= TARGET["nll_increase"])


def _judge(model, candidate, ids, mask, labels, base):
    """Speed, agreement with the original model and added loss of a candidate, against the target."""
    base_loss, base_tokens = base
    loss, tokens = score(candidate, ids, mask, labels)
    row = dict(**paired(*forward_seconds([model, candidate], ids, mask)),
               agreement=float((tokens == base_tokens).float().mean()), nll_increase=loss - base_loss)
    row["meets_target"] = _meets(row)
    return row


def sweep(model, rows, tolerances=(0.05, 0.1, 0.2, 0.3, 0.4, 0.5)):
    """For each tolerance: weights kept, speedup, agreement with the original model and loss increase."""
    ids, mask, labels = batch(rows)
    base = score(model, ids, mask, labels)
    out = []
    for tol in tolerances:
        small, stats = compress(model, tol)
        out.append(dict(tolerance=tol, **stats, **_judge(model, small, ids, mask, labels, base)))
    return dict(target=TARGET, sequences=len(rows), answer_tokens=int((labels[:, 1:] != -100).sum()),
                baseline_nll=base[0], rows=out, met=any(r["meets_target"] for r in out))


def retrain(student, teacher, rows, steps=200, batch_size=64, lr=2e-3, seed=0):
    """Fit a compressed model to the original's outputs on other sequences (distillation)."""
    import random

    import torch
    student.eval().requires_grad_(True)                  # evaluation mode: no dropout while fitting
    optimizer = torch.optim.Adam(student.parameters(), lr=lr)
    schedule = torch.optim.lr_scheduler.LinearLR(optimizer, 1.0, 0.05, steps)
    rng = random.Random(seed)
    for _ in range(steps):
        ids, mask, _ = batch(rng.sample(rows, min(batch_size, len(rows))))
        with torch.no_grad():
            target = teacher(input_ids=ids, attention_mask=mask).logits
        logits = student(input_ids=ids, attention_mask=mask).logits
        keep = mask.bool()
        loss = torch.nn.functional.kl_div(torch.nn.functional.log_softmax(logits[keep], -1),
                                          torch.nn.functional.softmax(target[keep], -1), reduction="batchmean")
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        schedule.step()
    return student.eval().requires_grad_(False)


def fixed_ranks(model, rows, others=(), ranks=(48, 32, 16), protect=("embed_out",), retrain_steps=200):
    """One rank for every large layer except the protected ones, without and with a short retraining.

    `rows` are scored; `others`, which must not overlap them, are what the retraining sees."""
    ids, mask, labels = batch(rows)
    base = score(model, ids, mask, labels)
    out = []
    for rank in ranks:
        small, stats = compress(model, 0.0, rank=rank, protect=protect)
        row = dict(rank=rank, **stats, as_factored=_judge(model, small, ids, mask, labels, base))
        if others and retrain_steps:
            row["retrained"] = dict(steps=retrain_steps,
                                    **_judge(model, retrain(small, model, list(others), retrain_steps), ids, mask, labels, base))
        out.append(row)
    return dict(protected=list(protect), rows=out,
                met=any(r[k]["meets_target"] for r in out for k in ("as_factored", "retrained") if k in r))


def eight_bit(model, rows, batch_sizes=(1, 16, 64, 512)):
    """8-bit weights in the linear layers (PyTorch dynamic quantization): agreement, loss and speed by batch size.

    Returns None where this PyTorch build cannot quantize."""
    import warnings

    import torch
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            small = torch.ao.quantization.quantize_dynamic(copy.deepcopy(model), {torch.nn.Linear}, dtype=torch.qint8)
    except Exception:                                    # the quantized backend is optional in PyTorch builds
        return None
    ids, mask, labels = batch(rows)
    base = score(model, ids, mask, labels)
    out = dict(**_judge(model, small, ids, mask, labels, base), sequences_per_call={})
    for size in batch_sizes:
        if size <= len(rows):
            part_ids, part_mask, _ = batch(rows[:size])
            slow, fast = forward_seconds([model, small], part_ids, part_mask)
            out["sequences_per_call"][str(size)] = dict(**paired(slow, fast),
                                                        fp32_ms_per_sequence=1e3 * statistics.median(slow) / size)
    return out


def native_precision(model, rows, bits=(16, 8), rounds=15):
    """The AXIOM-GTC engine at lower weight precision, one sequence per call: speed, agreement and loss.

    The engines take turns over the same sequences for `rounds` rounds; the speed is the median
    of the per-round ratios and comes with their range."""
    from .. import model as M
    engines = {}
    try:
        for b in (32, *bits):
            engines[b] = M.Scorer(model, uid=f"bits{b}", bits=b, capacity=256)
    except Exception as error:                           # precision support depends on the native build
        for scorer in engines.values():
            scorer.close()
        return dict(unavailable=repr(error))

    def answer_start(r):
        return next(j for j, t in enumerate(r) if t in (vocab.SEP, vocab.BAG)) + 1

    def judge(outputs):
        predictions, losses = [], []
        for r, y in zip(rows, outputs):
            for j in range(answer_start(r), len(r)):
                z = y[j - 1].astype(np.float64)
                z -= z.max()
                predictions.append(int(z.argmax()))
                losses.append(float(np.log(np.exp(z).sum()) - z[r[j]]))
        return np.array(predictions), float(np.mean(losses))

    seconds, outputs = {b: [] for b in engines}, {}
    try:
        for _ in range(rounds):
            for b, scorer in engines.items():
                start, outs = time.perf_counter(), []
                for r in rows:
                    scorer.engine.reset()
                    outs.append(scorer.engine.run(np.asarray(r, np.int64)).copy())
                seconds[b].append(time.perf_counter() - start)
                outputs[b] = outs
    finally:
        for scorer in engines.values():
            scorer.close()
    base_predictions, base_loss = judge(outputs[32])
    out = {}
    for b in bits:
        predictions, loss = judge(outputs[b])
        row = dict(**paired(seconds[32], seconds[b]), agreement=float((predictions == base_predictions).mean()),
                   nll_increase=loss - base_loss)
        row["meets_target"] = _meets(row)
        out[str(b)] = row
    out["rounds"] = rounds
    out["ms_per_sequence_at_32_bits"] = 1e3 * statistics.median(seconds[32]) / len(rows)
    return out
