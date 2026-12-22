"""Non-parametric training, grammar, budget, approvals and restart integrity."""
import json
import shutil

import numpy as np
import pytest

from axiom_loop import approval, cert, engine, memory, rsi, vocab
from axiom_loop.core import IntegrityError
from axiom_loop.domains import maggrav, nnps


def fitted(path, limit=96):
    pool = {
        "nnps": {"one": {"prompt": "01", "answer": vocab.NNPS_IDS[:2], "hidden": "private"}},
        "mag": {"one": {"prompt": "+0.0,+1.0", "answer": maggrav.from_tree(("*", "r", "s"))}},
        "self": {"rule": {"prompt": "Pna0h9", "answer": [vocab.SELF_IDS[0]]}},
    }
    memory.save(path, pool, {}, {"neighbors": 8, "shortlist": limit})
    assert "private" not in (path / memory.FILE).read_text()
    return memory.Scorer(path, rsi.DOMAINS, "unit")


@pytest.mark.parametrize("mod,text", [(nnps, "01"), (maggrav, "+0.0,+1.0")])
def test_retrieval_and_edits_obey_grammar(tmp_path, mod, text):
    sc = fitted(tmp_path)
    guide = sc.prepare(vocab.prompt_ids(mod.NAME, text), mod.GRAMMAR)
    assert 1 < len(guide.shortlist) == len(set(guide.shortlist)) <= 96
    for a in guide.shortlist:
        assert len(a) <= mod.GRAMMAR.max_nodes
        slots = 1
        for t in a:
            assert slots > 0
            slots += mod.GRAMMAR.arity[t] - 1
        assert slots == 0
    assert np.argmax(guide.distribution(())) == guide.shortlist[0][0]
    assert np.isclose(guide.distribution((200,)).sum(), 1)
    assert sc.dist(vocab.prompt_ids("self", "Pna0h9"), vocab.SELF_IDS)[0] > 0.5


def test_retrieval_never_bypasses_the_judge_or_budget(tmp_path):
    sc = fitted(tmp_path, limit=1)
    seen = []
    c = engine.TaskCtx("nnps", vocab.prompt_ids("nnps", "01"), nnps.GRAMMAR,
                       lambda a: seen.append(a) is None and a == (nnps.END,), 7)
    def search(budget):
        return engine.search(c, sc, ("-", "L", "*", "2", "*", "2", "o"), ("1",), budget)
    t = engine.TICKS
    setup = sc.setup_ticks("nnps")
    assert search(setup - 1).spent == 0 and not c.dists[sc.uid]         # setup is paid whole or not at all
    assert not search(setup + t["pop"] / 2).solved and not seen
    r = search(10000)
    assert r.solved and seen[0] == (0, 1, nnps.END) and seen[-1] == (nnps.END,)
    assert r.retrieved == 1 and r.forwards and len(seen) == r.verifies
    assert r == search(10000) and len(seen) == r.verifies
    assert r.spent == pytest.approx(setup + r.pops * t["pop"] + r.expands * t["expand"]
                                    + r.templates * t["template"] + r.verifies * 7 + r.forwards * memory.CALL)


def test_memory_without_examples_still_searches(tmp_path):
    memory.save(tmp_path, {d: {} for d in ("nnps", "mag", "self")}, {}, rsi.MEMORY_GENES)
    sc = memory.Scorer(tmp_path, rsi.DOMAINS, "empty")
    c = engine.TaskCtx("mag", vocab.prompt_ids("mag", "+0.0"), maggrav.GRAMMAR, lambda p: True, 18)
    r = engine.search(c, sc, ("L",), ("1",), 2000)
    assert r.solved and r.retrieved == 0


@pytest.fixture(scope="module")
def trained(tmp_path_factory):
    run = rsi.Run(tmp_path_factory.mktemp("memory"), scale="tiny", seed=9, backend="memory")
    run.run(generations=1)
    return run


def test_memory_resume_and_expired_worker(trained):
    resumed = rsi.Run(trained.dir, resume=True)
    assert resumed.backend == "memory" and resumed.spender.used == 1
    assert resumed.pool == trained.pool and resumed.used == trained.used
    resumed.run(generations=2)
    assert resumed.spender.used == 2
    with pytest.raises(IntegrityError, match="another worker"):
        trained.generation()


@pytest.mark.parametrize("file", ["state.json", "pool.json", "used.json"])
def test_resume_detects_inconsistent_checkpoint(tmp_path, trained, file):
    copy = shutil.copytree(trained.dir, tmp_path / "run")
    (copy / file).write_text("{}")
    with pytest.raises(IntegrityError, match="checkpoint"):
        rsi.Run(copy, resume=True)


def test_partial_generation_cannot_reuse_gate_draws(tmp_path, trained):
    copy = shutil.copytree(trained.dir, tmp_path / "run")
    resumed = rsi.Run(copy, resume=True)
    resumed.ledger.append("certificate", {"k": resumed.spender.used + 1})
    with pytest.raises(IntegrityError, match="incomplete"):
        rsi.Run(copy, resume=True)


def test_memory_signoff_and_tamper_detection(tmp_path, monkeypatch):
    def approve_test(self, last=False):
        self.status = "certified"
        return self.status

    monkeypatch.setattr(cert.Test, "decide", approve_test)
    run = rsi.Run(tmp_path, scale="tiny", backend="memory", approval="human")
    assert not run.generation()["adopted"]
    recs = run.ledger.records()
    pending = approval.pending2(recs)["g1"]
    artifact = run.mdir(pending["weights"]) / memory.FILE
    original = artifact.read_bytes()
    artifact.write_text(json.dumps({}))
    with pytest.raises(IntegrityError):
        approval.decide2(tmp_path, "g1", "reviewer")
    with pytest.raises(IntegrityError):
        rsi.load_scorer(tmp_path, recs, pending["weights"], "test")
    artifact.write_bytes(original)
    approval.decide2(tmp_path, "g1", "reviewer")
    assert approval.system(run.ledger.records())["weights"] == pending["weights"]
