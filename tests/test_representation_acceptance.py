"""The acceptance run, the end-to-end low-rank experiment and the published results."""
import json
from pathlib import Path

import torch

from axiom_loop import model as M, vocab
from axiom_loop.domains import nnps
from axiom_loop.representation import acceptance, neural

PUBLISHED = Path(__file__).resolve().parents[1] / "runs" / "representation" / "acceptance.json"


def test_quick_acceptance_run_reports_every_target():
    report = acceptance.run(quick=True)
    assert set(report) == {"exact transformations", "approximate transformations", "invariant discovery",
                           "program search", "tensor acceleration", "physical conservation", "scientific discovery",
                           "cross-domain transfer", "self-improvement"}
    assert len(report["exact transformations"]["measured"]) == 12
    assert all(v == "proved" for v in report["exact transformations"]["measured"].values())
    plans = report["tensor acceleration"]["measured"]["plans"]
    assert plans["no structure, 40 by 40"] == dict(by_count="dense", by_stopwatch="dense", speed_of_the_counted_choice=1.0)
    assert plans["circulant, 64 by 64"]["by_count"] == "circulant"
    assert report["invariant discovery"]["met"] and report["physical conservation"]["met"]
    assert report["cross-domain transfer"]["met"] and report["self-improvement"]["met"]
    assert report["program search"]["met"] is None and report["tensor acceleration"]["met"] is None
    assert all(entry["evidence"] for entry in report.values())
    assert report["scientific discovery"]["measured"]["power_transfer"]["selected"] == "K A B w sin(phi)"
    json.dumps(report, default=str)


def rows(n=12):
    return [vocab.sequence("nnps", nnps.prompt_text(t), nnps.to_answer((*t["hidden"]["prog"], nnps.END)))
            for t in nnps.make_tasks(4, n)]


def test_low_rank_layers_keep_outputs_only_when_the_rank_is_really_low():
    torch.manual_seed(0)
    model = M.build(0, num_hidden_layers=2)
    ids, mask, labels = neural.batch(rows())
    same, stats = neural.compress(model, 1e-9)
    assert stats["layers_replaced"] == 0 and stats["weights_after"] == stats["weights_before"]     # generic weights
    for module in model.modules():                              # plant rank 8 in every large layer
        if isinstance(module, torch.nn.Linear) and min(module.weight.shape) >= 32:
            out, inner = module.weight.shape
            module.weight.data = (torch.randn(out, 8) @ torch.randn(8, inner)) / 8
    small, stats = neural.compress(model, 1e-6)
    assert stats["layers_replaced"] > 0 and stats["weights_after"] < stats["weights_before"] / 2
    loss, tokens = neural.score(model, ids, mask, labels)
    loss_small, tokens_small = neural.score(small, ids, mask, labels)
    assert abs(loss - loss_small) < 1e-3 and bool((tokens == tokens_small).all())
    assert all(layer["rank"] == 8 and layer["cheaper"] for layer in neural.ranks(model, 1e-6))
    result = neural.sweep(model, rows(), tolerances=(1e-6,))
    assert result["rows"][0]["agreement"] == 1.0 and abs(result["rows"][0]["nll_increase"]) < 1e-3


def test_published_acceptance_results_are_consistent():
    published = json.loads(PUBLISHED.read_text())
    assert published["about"]["source"] == acceptance.source(), \
        "the package changed: rerun python -m axiom_loop.representation.acceptance (see docs/representation.md)"
    assert not published["about"]["quick"]
    report = published["targets"]
    assert all(entry["evidence"] and entry["target"] for entry in report.values())
    assert report["exact transformations"]["met"] and report["invariant discovery"]["measured"]["rate"] == 1.0
    search = report["program search"]
    assert search["met"] and search["measured"]["depth_4"]["reduction"] >= 0.3 > search["measured"]["depth_3"]["reduction"]
    assert search["measured"]["depth_4"]["identical_results"] == search["measured"]["depth_4"]["tasks"]
    tensor = report["tensor acceleration"]
    assert tensor["measured"]["kernel"]["speedup"] >= 1.25                    # one product, exactly low rank
    plans = tensor["measured"]["plans"]
    assert plans["rank 4, 1009 by 1009"]["by_stopwatch"] == "low rank"
    assert any(plan["by_count"] != plan["by_stopwatch"] for plan in plans.values())      # counts are not time
    assert tensor["met"] is False and not any(r["meets_target"] for r in tensor["measured"]["model"]["rows"])
    assert report["cross-domain transfer"]["met"] and report["self-improvement"]["met"]
    assert "constructed" in report["cross-domain transfer"]["evidence"]
    assert "constructed" in report["self-improvement"]["evidence"]
    assert report["scientific discovery"]["met"] is None and report["physical conservation"]["met"]
    account = report["physical conservation"]["measured"]
    assert account["momentum_residual"] <= account["roundoff_bound"]
    assert abs(account["energy_drift"]["observed_order"] - 2) < 0.1
