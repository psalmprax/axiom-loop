"""The controls must reproduce what they explain and must not be fooled by a five-input check."""
import gzip
import json
from pathlib import Path
import shutil

import pytest

from axiom_loop.core import IntegrityError, file_digest
from axiom_loop.discovery import campaign, controls
from axiom_loop.domains import nnps
from axiom_loop.research.cohort import dump, load
from axiom_loop.synthesis import scale, short

REPORTS = Path(__file__).resolve().parents[1] / "runs" / "discovery"
REVERSE, SORT, NEGATE, ABSOLUTE = 0, 1, 7, 9


def test_panels_are_fixed_and_follow_the_generator():
    a, wide = controls.panel(), controls.panel(True)
    assert a == controls.panel() and len(a) == controls.PANEL == len(wide)
    assert all(6 <= len(x) <= 9 and all(-9 <= v <= 9 for v in x) for x in a)
    assert min(map(len, wide)) < 6 and wide != a


def test_same_function_under_another_spelling():
    scorer = controls.Scorer(controls.panel()).learn([[SORT], [ABSOLUTE]])
    assert scorer.group([SORT]) == "sequence"
    assert scorer.group([REVERSE, SORT]) == "function"
    assert scorer.group([NEGATE, ABSOLUTE]) == "function"
    assert scorer.group([REVERSE]) == "unseen"
    assert scorer.agree([REVERSE, SORT], [SORT]) and not scorer.agree([ABSOLUTE], [NEGATE])


def test_five_inputs_can_pass_a_wrong_program():
    # Absolute value and "reverse twice" agree on every list without a negative number.
    hidden = [[3, 1, 4, 1, 5, 9], [2, 7, 1, 8, 2, 8], [0, 5, 7, 7, 2, 1], [6, 6, 2, 0, 3, 4], [9, 8, 7, 6, 5, 4]]
    task = {"hidden": {"prog": [ABSOLUTE], "gen_ins": hidden, "gen_outs": hidden}}
    wrong = [REVERSE, REVERSE, nnps.END]
    assert nnps.truth(task, wrong)
    assert not controls.Scorer(controls.panel()).agree(task["hidden"]["prog"], wrong[:-1])


@pytest.fixture(scope="module")
def trial(tmp_path_factory):
    root = tmp_path_factory.mktemp("trial")
    programs = [[i] for i in range(nnps.END)] + [[SORT, REVERSE], [REVERSE, SORT, REVERSE]]
    dump(root / "compact.json", {"programs": programs, "used": []})
    plan = dict(domain="nnps", shards=2, size=60, seed=5, parent="test", source=scale.files("nnps"),
                judge=scale.pins("nnps").commit, model=file_digest(root / "compact.json"))
    (root / "nnps").mkdir()
    dump(root / "nnps/plan.json", plan)
    binary = short.build(root / "batch")
    for i in range(plan["shards"]):
        scale.shard((root / "nnps", plan, i, root / "compact.json", binary))
    dump(root / "nnps/summary.json", scale.summarize(root / "nnps", plan, set()))
    return root


def test_controls_reproduce_a_small_trial(trial, tmp_path):
    report = controls.run(trial, tmp_path / "controls.json", shards=2, workers=1)
    both, ranked, alone = (report["search"]["modes"][k] for k in ("list and search", "list only", "search only"))
    assert both["n"] == ranked["n"] == alone["n"] == 120
    assert both["wins"] == both["losses"] == 0 and ranked["wins"] == 0
    assert ranked["answered"] <= both["answered"] and ranked["hidden"] <= both["hidden"]
    assert alone["answered"] > 0 and alone["strict"] <= alone["hidden"]
    scores, groups = report["strict"], report["coverage"]
    assert scores["n"] == 120 and scores["hidden"] == both["hidden"] and scores["strict"] == both["strict"]
    assert sum(scores["per_shard"]) == scores["strict"] <= scores["hidden"]
    assert sum(groups[g]["n"] for g in controls.GROUPS) == 120 and groups["sequence"]["n"] > 0
    assert sum(groups[g]["hidden"] for g in controls.GROUPS) == scores["hidden"]
    assert "campaign" not in report and report["equations"]["signatures"] > 0
    assert report["list"] == {"programs": 26, "by_length": {"1": 24, "2": 1, "3": 1}, "complete_up_to": 1}
    assert load(tmp_path / "controls.json") == json.loads(json.dumps(report))
    with pytest.raises(ValueError):
        controls.run(trial, tmp_path / "controls.json")


def test_controls_refuse_a_changed_archive(trial, tmp_path):
    copy = Path(shutil.copytree(trial, tmp_path / "copy"))
    with gzip.open(copy / "nnps/0.jsonl.gz", "rt") as stream:
        rows = [json.loads(line) for line in stream]
    rows[0][2] = not rows[0][2]
    with gzip.open(copy / "nnps/0.jsonl.gz", "wt") as stream:
        stream.write("".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows))
    with pytest.raises(IntegrityError, match="shard changed"):
        controls.strict(copy, 1, 1)
    receipt = load(copy / "nnps/0.json")
    dump(copy / "nnps/0.json", dict(receipt, sha256=file_digest(copy / "nnps/0.jsonl.gz")))
    with pytest.raises(IntegrityError, match="hidden verdict"):
        controls.strict(copy, 1, 1)
    dump(copy / "compact.json", {"programs": [[SORT]], "used": []})
    with pytest.raises(IntegrityError, match="ranked list"):
        controls.opened(copy)


def test_campaign_split_reproduces_the_monitors(tmp_path):
    campaign.run(tmp_path, rounds=3, batch=50, gate=30, monitor=20, seed=82)
    split = controls.campaign(tmp_path)
    assert set(split["rounds"]) == {"0", "3"}
    for row in split["rounds"].values():
        for name, panels in row.items():
            for groups in panels.values():
                assert sum(g["n"] for g in groups.values()) == 20
                assert groups["unseen"]["strict"] == 0          # only taught programs can be returned
                assert all(g["strict"] <= g["correct"] <= g["solved"] <= g["n"] for g in groups.values())
                assert (groups["sequence"]["n"] == 0) == (name == "held_program")
    result = load(tmp_path / "result.json")
    dump(tmp_path / "result.json", dict(result, task_keys="0" * 64))
    with pytest.raises(IntegrityError):
        controls.campaign(tmp_path)


def test_published_controls_are_consistent():
    report, audit = load(REPORTS / "controls.json"), load(REPORTS / "audit.json")
    scores, groups = report["strict"], report["coverage"]
    assert scores["n"] == audit["domains"]["nnps"]["n"] and scores["hidden"] == audit["domains"]["nnps"]["correct"]
    assert sum(scores["per_shard"]) == scores["strict"] <= scores["hidden"]
    assert scores["agree_on_panel_but_fail_hidden"] < 100 and scores["shards"] == groups["shards"] == 500
    assert sum(groups[g]["n"] for g in controls.GROUPS) == scores["n"]
    assert sum(groups[g]["strict"] for g in controls.GROUPS) == scores["strict"]
    paired = load(REPORTS / "paired.json")["counts"]
    both = report["search"]["modes"]["list and search"]
    assert (both["n"], both["hidden"], both["steps"]) == (paired["n"], paired["new"], paired["new_steps"])
    assert report["model"] == audit["rank"] and report["list"]["programs"] == audit["training"]["order"]
    assert report["list"]["complete_up_to"] == 3
    assert report["equations"]["distinct_correct_answers"] == audit["domains"]["mag"]["programs"]
    assert report["equations"]["correct"] == audit["domains"]["mag"]["correct"]
    history = load(REPORTS / "learning.json")
    for published in history["curve"]:
        row = report["campaign"]["rounds"].get(str(published["round"]))
        for name in ("general", "held_program") if row else ():
            for panel in row[name].values():
                assert sum(g["correct"] for g in panel.values()) == published[name]["correct"]
                assert sum(g["n"] for g in panel.values()) == history["config"]["monitor"]
                assert panel["unseen"]["strict"] == 0
