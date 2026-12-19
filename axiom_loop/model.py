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
          seed: int = 0, threads: int = 2):
    """Next-token loss on answer tokens only (everything after <sep>). Returns the mean loss of the last 50 steps."""
    import torch
    torch.set_num_threads(threads)
    if not sequences:
        return model.eval().requires_grad_(False), float("nan")
    rng = random.Random(seed)
    torch.manual_seed(seed)
    model.train().requires_grad_(True)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 30) * max(0.1, 1 - s / steps))
    losses = []
    for _ in range(steps):
        rows = [sequences[rng.randrange(len(sequences))] for _ in range(batch)]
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
        losses.append(float(loss.detach()))
    model.eval().requires_grad_(False)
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
