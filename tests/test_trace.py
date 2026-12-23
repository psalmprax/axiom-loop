"""The source-path study: the trace does not change the solver, and the saved run is what it says."""

from pathlib import Path

import pytest

from axiom_loop.core import IntegrityError
from axiom_loop.discovery import landmarks as lm
from axiom_loop.discovery import programs
from axiom_loop.investigation import trace
from axiom_loop.research.cohort import dump, load

REPORT = Path(__file__).resolve().parents[1] / "runs" / "investigation" / "source-path.json"


def test_saved_run_is_reproduced_without_searching():
    s = trace.audit(REPORT)
    assert [s[a]["strict"] for a in trace.ARMS] == [1, 2, 5, 17, 48, 3]
    assert s["rule"]["build_a_ranker"] is True


def test_a_changed_answer_is_noticed(tmp_path):
    data = load(REPORT)
    row = next(r for r in data["rows"] if r["keep100"]["strict"])
    row["keep100"]["strict"] = False
    dump(tmp_path / "bad.json", data)
    with pytest.raises(IntegrityError):
        trace.audit(tmp_path / "bad.json")


def test_tracing_leaves_the_plain_search_alone_and_keeping_the_path_finds_it(tmp_path):
    ops = load(lm.REPORTS / "operators.json")["ops"]
    task = trace.draw(trace.PRACTICE, 1)[0]
    exe, plain = programs.build(tmp_path / "t", trace=True), programs.build(tmp_path / "p")
    got = trace.execute((exe, ops, task, "plain", 0))
    for mode, steps in enumerate(got["work"]):
        p, c = programs.search(plain, [task], ops, trace.LENGTH, 600_000, 512, mode)
        assert c["steps"] == steps and p == (got["p"] if mode + 1 == len(got["work"]) else None)
    assert trace.execute((exe, ops, task, "keep100", 0))["modes"][0]["furthest"] > got["modes"][0]["furthest"]


def test_follow_reads_the_last_level_that_kept_the_path():
    text = "G 1 1 1\nR 1 1 3 20\nN 1 1 3 20\nG 2 2 2\nR 2 2 700 900\nN 2 2 700 900\n"
    m = trace.follow(text, 512)
    assert (m["furthest"], m["level"], m["why"], m["rank"], m["candidates"]) == (1, 1, "ranked_out", 700, 900)
    assert trace.follow("R 1 1 3 20\nB 2 1\n", 512)["why"] == "budget"
