"""The acceptance run, the end-to-end model experiments and the published results."""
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
    assert report["program search"]["met"] is None and report["tensor acceleration"]["met"] is None
    assert all(entry["evidence"] for entry in report.values())
    discovery = report["scientific discovery"]
    assert discovery["met"] is True and "published measurements" in discovery["evidence"]
    assert discovery["measured"]["simulated"]["power_transfer"]["selected"] == "K A B w sin(phi)"
    assert discovery["measured"]["published_measurements"]["orbits"]["nearest_simple_exponent"] == "3/2"
    # Transfer and self-improvement are judged by the loop's own experiments, not by the selector's toy.
    for name in ("cross-domain transfer", "self-improvement"):
        assert "loop" in report[name]["evidence"] and "selector" in report[name]["measured"]
    registered = report["self-improvement"]["measured"]["loop"]["registered"]
    assert registered["file"] == "runs/exp1/results.json" and set(registered["seeds"]) == {"0", "1"}
    assert report["self-improvement"]["met"] is False           # the self arm was not cheaper than the frozen arm
    json.dumps(report, default=str)
    extras = acceptance.extras(quick=True)
    assert sum(row["problems"] for row in extras["fewest operations against fastest"].values()) == 12


def test_loop_evidence_reads_only_what_is_there(tmp_path):
    assert acceptance.loop_evidence(tmp_path) == {}
    evidence = acceptance.loop_evidence()
    for part in evidence.values():
        assert part["file"].startswith("runs/") and len(part["sha256"]) == 64
    assert acceptance.source() == acceptance.source() and len(acceptance.source()) == 64


def rows(n=12, seed=4):
    return [vocab.sequence("nnps", nnps.prompt_text(t), nnps.to_answer((*t["hidden"]["prog"], nnps.END)))
            for t in nnps.make_tasks(seed, n)]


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


def test_fixed_ranks_protect_a_layer_and_retraining_sees_other_sequences():
    torch.manual_seed(1)
    model = M.build(1, num_hidden_layers=2)
    scored, practice = rows(10, seed=5), rows(30, seed=6)
    small, stats = neural.compress(model, 0.0, rank=16, protect=("embed_out",))
    replaced = [name for name, module in small.named_modules() if isinstance(module, torch.nn.Sequential)]
    assert stats["layers_replaced"] == len(replaced) > 0 and not any(name.endswith("embed_out") for name in replaced)
    assert isinstance(small.embed_out, torch.nn.Linear)
    everything, _ = neural.compress(model, 0.0, rank=16)
    assert isinstance(everything.embed_out, torch.nn.Sequential)
    report = neural.fixed_ranks(model, scored, practice, ranks=(16,), retrain_steps=3)
    row = report["rows"][0]
    assert report["protected"] == ["embed_out"] and row["rank"] == 16 and row["retrained"]["steps"] == 3
    assert 0 <= row["as_factored"]["agreement"] <= 1 and 0 <= row["retrained"]["agreement"] <= 1
    assert "retrained" not in neural.fixed_ranks(model, scored, ranks=(16,))["rows"][0]
    pool = {"nnps": {str(i): {"prompt": nnps.prompt_text(t), "answer": nnps.to_answer((*t["hidden"]["prog"], nnps.END))}
                     for i, t in enumerate(nnps.make_tasks(7, 20))}, "mag": {}}
    kept = neural.sequences(pool, limit=5)
    rest = neural.others(pool, kept)
    assert kept and rest and not set(map(tuple, kept)) & set(map(tuple, rest))


def test_lower_precision_is_measured_in_pytorch_and_in_the_native_engine():
    model = M.build(2, num_hidden_layers=2)
    scored = rows(8, seed=8)
    eight = neural.eight_bit(model, scored, batch_sizes=(1, 4))
    if eight is not None:                                       # this PyTorch build can quantize
        assert set(eight["sequences_per_call"]) == {"1", "4"} and 0 <= eight["agreement"] <= 1
        low, high = eight["speedup_range"]
        assert low <= eight["speedup"] <= high                  # a median and the range it came from
    native = neural.native_precision(model, scored, rounds=3)
    if "unavailable" not in native:
        assert set(native) == {"16", "8", "rounds", "ms_per_sequence_at_32_bits"} and native["rounds"] == 3
        assert native["16"]["agreement"] > 0.9 and abs(native["16"]["nll_increase"]) < 0.05
        low, high = native["8"]["speedup_range"]
        assert low <= native["8"]["speedup"] <= high and isinstance(native["8"]["meets_target"], bool)


def test_a_speed_is_a_median_ratio_with_its_range():
    assert neural.paired([2.0, 3.0, 4.0], [1.0, 1.0, 4.0]) == dict(speedup=2.0, speedup_range=[1.0, 3.0])


def test_a_sustained_speed_needs_every_turn_to_reach_the_target():
    row = dict(speedup=1.3, speedup_range=[1.2, 1.4], agreement=1.0, nll_increase=0.0)
    assert not neural._meets(row)                               # the median alone would pass
    assert neural._meets(dict(row, speedup_range=[1.26, 1.4]))
    assert not neural._meets(dict(row, speedup_range=[1.26, 1.4], agreement=0.97))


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
    tensor = report["tensor acceleration"]["measured"]
    assert tensor["kernel"]["speedup"] >= 1.25                               # one product, exactly low rank
    assert tensor["plans"]["rank 4, 1009 by 1009"]["by_stopwatch"] == "low rank"
    assert any(plan["by_count"] != plan["by_stopwatch"] for plan in tensor["plans"].values())      # counts are not time
    # Low rank and 8-bit weights miss the target; reusing the prompt meets it where the model is consulted at every step.
    assert not any(r["meets_target"] for r in tensor["model"]["rows"]) and not tensor["fixed_ranks"]["met"]
    rewound = tensor["search"]["with rewind"]["rules"]
    assert rewound["model at every step"]["speed"] >= 1.25 and rewound["model at every step"]["tokens_saved"] > 0.5
    assert rewound["the run's certified rules"]["speed"] < 1.25              # the model is hardly consulted there
    assert tensor["search"]["continue or start over"]["rules"]["model at every step"]["speed"] < 1.25
    assert report["tensor acceleration"]["met"] is True
    assert "not a different tensor form" in report["tensor acceleration"]["met_by"]
    assert report["tensor acceleration"]["tensor_forms_that_meet_it"] == []
    assert tensor["eight_bit"]["sequences_per_call"]["1"]["speedup"] < 1.25      # the search sends one sequence per call
    assert report["tensor acceleration"]["met_under_the_run_s_certified_rules"] is False
    for precision in ("16", "8"):                                            # complete agreement, too little speed
        row = tensor["native_precision"][precision]
        assert row["agreement"] == 1.0 and row["speedup_range"][0] <= row["speedup"] <= row["speedup_range"][1]
    discovery = report["scientific discovery"]
    assert discovery["met"] and discovery["measured"]["published_measurements"]["orbits"]["largest_error_on_unseen_bodies"] < 0.02
    transfer, improvement = report["cross-domain transfer"], report["self-improvement"]
    assert transfer["measured"]["loop"]["file"] == "runs/transfer-s1/results.json"
    assert transfer["measured"]["loop"]["first_run"]["file"] == "runs/transfer-s0/uniform_control.json"
    controls = [t for t in transfer["measured"]["loop"]["tests"] if t["test"].startswith("control")]
    carried = [t for t in transfer["measured"]["loop"]["tests"] if t["test"].startswith("transfer")]
    assert len(controls) == len(carried) == 2
    assert transfer["met"] == all(t["status"] == "certified" for t in carried)
    assert improvement["met"] is False
    equal = improvement["measured"]["loop"]["equal_real_time"]
    assert equal["solved"]["frozen-hand"] > equal["solved"]["plain enumerator"] > equal["solved"]["blind-tuned"]
    assert report["physical conservation"]["met"]
    account = report["physical conservation"]["measured"]
    assert account["momentum_residual"] <= account["roundoff_bound"]
    assert abs(account["energy_drift"]["observed_order"] - 2) < 0.1
    assert "fewest operations against fastest" in published["extras"]
