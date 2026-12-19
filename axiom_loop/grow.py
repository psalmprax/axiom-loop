"""Growing the model without changing what it computes.

deepen  adds a transformer layer whose two output projections are zero, so it adds nothing to
        the residual stream.
widen   adds units to every MLP with zero outgoing weights.

Either way every logit is unchanged at the moment of growth (tests check this against torch and
against the axiom-gtc engine). A grown child therefore starts exactly where its parent is, and is
judged only on what training then makes of the extra capacity, at the higher compute it costs.
"""
from __future__ import annotations

import copy


def _fresh(config, seed: int):
    import torch
    from transformers import GPTNeoXForCausalLM
    torch.manual_seed(seed)
    return GPTNeoXForCausalLM(config)


def deepen(model, seed: int = 0):
    import torch
    cfg = copy.deepcopy(model.config)
    cfg.num_hidden_layers += 1
    new = _fresh(cfg, seed)
    result = new.load_state_dict(model.state_dict(), strict=False)
    if result.unexpected_keys or not all(f".layers.{cfg.num_hidden_layers - 1}." in k for k in result.missing_keys):
        raise ValueError("deepen: parent weights do not line up with the grown model")
    last = new.gpt_neox.layers[-1]
    with torch.no_grad():
        for lin in (last.attention.dense, last.mlp.dense_4h_to_h):
            lin.weight.zero_()
            lin.bias.zero_()
    return new.eval().requires_grad_(False)


def widen(model, factor: float = 1.5, seed: int = 0):
    cfg = copy.deepcopy(model.config)
    m = cfg.intermediate_size
    cfg.intermediate_size = int(m * factor)
    new = _fresh(cfg, seed)
    sd = new.state_dict()
    for k, v in model.state_dict().items():
        if sd[k].shape == v.shape:
            sd[k] = v.clone()
        elif k.endswith("mlp.dense_h_to_4h.weight") or k.endswith("mlp.dense_h_to_4h.bias"):
            sd[k] = sd[k].clone()
            sd[k][:m] = v                       # old units keep their weights, new units start random
        elif k.endswith("mlp.dense_4h_to_h.weight"):
            sd[k] = sd[k].clone().zero_()
            sd[k][:, :m] = v                    # new units feed nothing forward yet
        else:
            raise ValueError(f"widen: unexpected shape change in {k}")
    new.load_state_dict(sd)
    return new.eval().requires_grad_(False)


def apply(model, edit: str, seed: int = 0):
    if edit == "deepen":
        return deepen(model, seed)
    if edit == "widen":
        return widen(model, 1.5, seed)
    raise ValueError(edit)
