"""The shared model: a GPT-NeoX built from scratch, trained on CPU, executed by axiom-gtc.

Training uses torch autograd on CPU. Every proposal the loop makes, and every
reply the served endpoint gives, comes from axiom-gtc's native NeoX engine
(``NativeNeoX``), not from torch.
"""
from __future__ import annotations

import json
import os
import random
import sys
from pathlib import Path
from typing import Sequence

import numpy as np

from . import vocab

CONFIG = dict(vocab_size=vocab.VOCAB, hidden_size=128, num_hidden_layers=4, num_attention_heads=4,
              intermediate_size=512, max_position_embeddings=256, rotary_pct=0.25, hidden_act="gelu",
              use_parallel_residual=True, tie_word_embeddings=False, layer_norm_eps=1e-5)


def _gtc_paths() -> tuple[str, str]:
    src = os.environ.get("AXIOM_GTC_SRC", "/home/claude/work/axiom-gtc-v2/src")
    lib = os.environ.get("AXIOM_GTC_LIB", "/home/claude/work/gtc-build-final/libaxiom_gtc_native.so")
    return src, lib


def build(seed: int = 0, **overrides):
    import torch
    from transformers import GPTNeoXConfig, GPTNeoXForCausalLM
    torch.manual_seed(seed)
    return GPTNeoXForCausalLM(GPTNeoXConfig(**{**CONFIG, **overrides})).eval().requires_grad_(False)


def save(model, path: str | Path) -> None:
    from safetensors.torch import save_file
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    save_file({k: v.contiguous() for k, v in model.state_dict().items()}, str(path / "model.safetensors"))
    (path / "config.json").write_text(json.dumps(model.config.to_dict(), sort_keys=True, default=str))


def load(path: str | Path):
    import torch
    from safetensors.torch import load_file
    from transformers import GPTNeoXConfig, GPTNeoXForCausalLM
    path = Path(path)
    cfg = GPTNeoXConfig.from_dict(json.loads((path / "config.json").read_text()))
    model = GPTNeoXForCausalLM(cfg)
    model.load_state_dict(load_file(str(path / "model.safetensors")))
    return model.eval().requires_grad_(False)


def train(model, sequences: Sequence[list[int]], *, steps: int, batch: int = 64, lr: float = 1e-3,
          seed: int = 0, threads: int = 2, checkpoint: str | Path | None = None,
          resume: bool = False, checkpoint_every: int = 10, stop_after: int | None = None):
    """Actual answer-token CPU training; optional sealed optimizer-step resume.

    ``steps`` is the original total schedule, even on resume. Recreate the
    original parent and ordered examples; changing either fails closed. A
    deliberate partial run raises TrainingInterrupted, not a candidate result.
    """
    import math
    import torch
    from contextlib import nullcontext
    from . import training_checkpoint as C
    from .checkpoint_io import checkpoint_lock
    if (type(steps) is not int or steps < 1 or type(batch) is not int or batch < 1
        or type(threads) is not int or threads < 1 or type(seed) is not int
        or type(lr) not in (int,float) or not math.isfinite(lr) or lr <= 0
        or type(checkpoint_every) is not int or checkpoint_every < 1
        or (stop_after is not None and (type(stop_after) is not int or stop_after < 1))
        or ((resume or stop_after is not None) and checkpoint is None)):
        raise ValueError("invalid training schedule/checkpoint options")
    torch.set_num_threads(threads)
    if not sequences:
        if resume or stop_after is not None:
            raise ValueError("cannot resume empty training")
        return model.eval().requires_grad_(False), float("nan")
    path = Path(checkpoint) if checkpoint is not None else None
    if path is not None:
        sequences = [list(row) for row in sequences]
    with checkpoint_lock(path) if path is not None else nullcontext():
        if path is not None and path.exists() != resume:
            raise ValueError("training checkpoint already exists; explicitly resume it" if path.exists()
                             else "no training checkpoint to resume")
        ident = C.identity(model, sequences, steps=steps, batch=batch, lr=lr, seed=seed, threads=threads) if path else None
        rng = random.Random(seed)
        torch.manual_seed(seed)
        model.train().requires_grad_(True)
        opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
        sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 30) * max(0.1, 1 - s / steps))
        done, losses, chain = 0, [], C.ZERO_CHAIN
        if resume:
            done, losses, chain = C.restore(path, ident, model, opt, sched, rng)
        elif path:
            C.save(path, ident, model, opt, sched, rng, done, losses, chain, sequences)
        end = steps if stop_after is None else min(steps, done + stop_after)
        for step in range(done, end):
            indices = [rng.randrange(len(sequences)) for _ in range(batch)]
            rows = [sequences[i] for i in indices]
            width = max(map(len, rows))
            ids = torch.full((batch, width), vocab.PAD)
            labels = torch.full((batch, width), -100)
            mask = torch.zeros((batch, width), dtype=torch.long)
            for i, r in enumerate(rows):
                ids[i, :len(r)] = torch.tensor(r)
                mask[i, :len(r)] = 1
                sep = next(j for j, t in enumerate(r) if t in (vocab.SEP, vocab.BAG))
                labels[i, sep + 1:len(r)] = torch.tensor(r[sep + 1:])
            loss = model(input_ids=ids, attention_mask=mask, labels=labels).loss
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            value = float(loss.detach())
            if not math.isfinite(value):
                raise ValueError("non-finite training loss; checkpoint not advanced")
            losses.append(value)
            if path:
                chain = C.advance_chain(chain, indices)
                if (step + 1) % checkpoint_every == 0 or step + 1 == end:
                    C.save(path, ident, model, opt, sched, rng, step + 1, losses, chain, sequences)
        model.eval().requires_grad_(False)
        if end < steps:
            raise C.TrainingInterrupted(end)
        return model, float(np.mean(losses[-50:]))


BASE_LAYER_COST = 4 * 128 ** 2 + 2 * 128 * 512


def cost_factor(config) -> float:
    """Compute per token relative to the starting model (4 layers, 128 wide, 512 MLP)."""
    h, m = config.hidden_size, config.intermediate_size
    return config.num_hidden_layers / 4 * (4 * h * h + 2 * h * m) / BASE_LAYER_COST


class Scorer:
    """Next-token distributions over an allowed answer vocabulary, computed by axiom-gtc NativeNeoX."""

    name = "model"
    is_model = True

    def __init__(self, model, *, uid: str = "model", bits: int = 32, threads: int = 1, capacity: int = 256):
        self.uid = uid
        self.factor = cost_factor(model.config)
        src, lib = _gtc_paths()
        if src not in sys.path:
            sys.path.insert(0, src)
        from axiom_gtc.native_neox import NativeNeoX
        self.engine = NativeNeoX(model, lib, bits=bits, capacity=capacity, threads=threads)
        self.cache: dict[tuple[int, ...], np.ndarray] = {}
        self.forwards = 0

    def logits(self, ids: Sequence[int]) -> np.ndarray:
        key = tuple(ids)
        hit = self.cache.get(key)
        if hit is None:
            self.engine.reset()
            hit = self.engine.run(np.asarray(key, np.int64), last_only=True)[0]
            self.forwards += 1
            if len(self.cache) > 200_000:
                self.cache.clear()
            self.cache[key] = hit
        return hit

    def dist(self, ids: Sequence[int], allowed: Sequence[int]) -> np.ndarray:
        z = self.logits(ids)[list(allowed)].astype(np.float64)
        z = np.exp(z - z.max())
        return z / z.sum()

    def close(self) -> None:
        self.engine.close()


class UniformScorer:
    """The non-neural baseline: every allowed token equally likely."""

    name = "uniform"
    uid = "uniform"
    is_model = False
    factor = 0.0
    forwards = 0

    def dist(self, ids: Sequence[int], allowed: Sequence[int]) -> np.ndarray:
        return np.full(len(allowed), 1.0 / len(allowed))

    def close(self) -> None:
        pass


def greedy(scorer, prompt: list[int], allowed: list[int], max_len: int) -> list[int]:
    """Greedy decode of up to max_len answer tokens, stopping at <eos>."""
    out: list[int] = []
    choices = [*allowed, vocab.EOS]
    for _ in range(max_len):
        p = scorer.dist(prompt + out, choices)
        t = choices[int(np.argmax(p))]
        if t == vocab.EOS:
            break
        out.append(t)
    return out
