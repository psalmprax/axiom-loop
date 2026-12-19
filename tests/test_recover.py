"""A generation lost to a crash is closed without letting any of its tasks be drawn again."""
import fcntl
import json
from pathlib import Path
import shutil

import pytest

from axiom_loop import approval, cert, recover, rsi
from axiom_loop.core import IntegrityError, Ledger, file_digest


class Crash(Exception):
    pass


def boom(*args, **kwargs):
    raise Crash


def watch(patch):
    """Record every task the loop draws, as (project, key)."""
    seen, original = [], rsi.Run.fresh

    def fresh(self, dom, n, purpose):
        tasks = original(self, dom, n, purpose)
        seen.extend((dom, rsi.DOMAINS[dom].novel_key(t)) for t in tasks)
        return tasks

    patch.setattr(rsi.Run, "fresh", fresh)
    return seen


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    run = rsi.Run(tmp_path_factory.mktemp("recover") / "run", scale="tiny", seed=11, backend="memory")
    run.run(generations=1)
    return run.dir


def lose(folder, damage, **settings):
    """Run one more generation that crashes where `damage` says. Returns the dead run and its draws."""
    with pytest.MonkeyPatch.context() as patch:
        draws = watch(patch)
        run = rsi.Run(folder, resume=True) if (folder / "ledger.jsonl").exists() else rsi.Run(folder, **settings)
        damage(patch)
        with pytest.raises(Crash):
            run.generation()
    return run, draws


def carry_on(folder, dead, draws, attempts):
    """After recovery the pinned loop resumes, has burned everything the dead run touched, and goes on."""
    with pytest.MonkeyPatch.context() as patch:
        later = watch(patch)
        run = rsi.Run(folder, resume=True)
        assert all(dead.used[d] <= run.used[d] for d in rsi.DOMAINS)       # drawn and practised tasks alike
        assert all(run.state["streams"].get(s, 0) >= i for s, i in dead.state["streams"].items())
        assert run.spender.used == attempts
        number = run.state["generation"]
        assert run.generation()["generation"] == number + 1
    assert draws and later and not set(later) & set(draws)
    records = Ledger(folder / "ledger.jsonl").records()
    assert [r["payload"]["k"] for r in records if r["kind"] == "certificate"] == list(range(1, run.spender.used + 1))
    return run, records


def copy(base, tmp_path):
    return Path(shutil.copytree(base, tmp_path / "run"))


@pytest.mark.parametrize("step", ["train", "rule_round"])
def test_a_generation_lost_before_its_test_is_abandoned(base, tmp_path, step):
    folder = copy(base, tmp_path)
    dead, draws = lose(folder, lambda patch: patch.setattr(rsi.Run, step, boom))
    with pytest.raises(IntegrityError, match="incomplete"):
        rsi.Run(folder, resume=True)                       # the loop itself still refuses
    report = recover.recover(folder, "tester")
    assert report["status"] == "abandoned" and report["generation"] == 2
    assert report["practice_tasks_replayed"] and report["certificate_attempt_burned"] is None
    assert all(n > 0 for n in report["draws_burned"].values())
    run, records = carry_on(folder, dead, draws, attempts=1)
    closed = next(r["payload"] for r in records if r["kind"] == "generation" and r["payload"]["generation"] == 2)
    assert closed["test"] == "abandoned" and closed["abandoned"]["by"] == "tester" and not closed["adopted"]
    assert recover.recover(folder, "tester")["status"] == "clean"
    assert not (folder / recover.BACKUP).exists()


def test_an_interrupted_certificate_attempt_is_spent(base, tmp_path):
    folder = copy(base, tmp_path)
    dead, draws = lose(folder, lambda patch: patch.setattr(cert.Test, "decide", boom))
    assert dead.spender.used == 2 and any(s.endswith("/gate") for s in dead.state["streams"])
    report = recover.recover(folder, "tester")
    assert report["certificate_attempt_burned"] == 2
    run, records = carry_on(folder, dead, draws, attempts=2)
    lost = next(r["payload"] for r in records if r["kind"] == "certificate" and r["payload"]["k"] == 2)
    assert lost["status"] == "interrupted" and lost["pairs"] == 0 and lost["generation"] == 2
    assert run.spender.used == 3                                # the next generation got a new, smaller share


def test_a_recorded_verdict_and_promotion_survive(base, tmp_path):
    folder = copy(base, tmp_path)

    def certify(self, last=False):
        self.status = "certified"
        return self.status

    def damage(patch):
        patch.setattr(cert.Test, "decide", certify)
        patch.setattr(rsi.Run, "save_state", boom)

    dead, draws = lose(folder, damage)
    before = approval.system(Ledger(folder / "ledger.jsonl").records())
    assert before["weights"].startswith("g2-")                  # promoted, then the process died
    report = recover.recover(folder, "tester")
    assert report["kept"] == ["certificate", "promote"] and report["certificate_attempt_burned"] is None
    # Its learning is dropped (training goes on from the last sealed child); its promotion is not.
    assert json.loads((folder / "state.json").read_text())["parent"].startswith("g1-")
    run, records = carry_on(folder, dead, draws, attempts=2)
    closed = next(r["payload"] for r in records if r["kind"] == "generation" and r["payload"]["generation"] == 2)
    assert closed["adopted"] and closed["test"] == "abandoned"
    assert approval.system([r for r in records if r["payload"].get("generation") != 3]) == before
    sealed = next(r["payload"]["abandoned"] for r in records if r["payload"].get("abandoned"))
    assert sealed["kept"] == ["certificate", "promote"] and sealed["draws_burned"]["nnps"] > 0


def test_a_system_waiting_for_sign_off_survives(tmp_path):
    def certify(self, last=False):
        self.status = "certified"
        return self.status

    folder = tmp_path / "run"
    rsi.Run(folder, scale="tiny", seed=5, backend="memory", approval="human").run(generations=1)

    def damage(patch):
        patch.setattr(cert.Test, "decide", certify)
        patch.setattr(rsi.Run, "save_state", boom)

    dead, draws = lose(folder, damage)
    recover.recover(folder, "tester")
    waiting = approval.pending2(Ledger(folder / "ledger.jsonl").records())
    assert "g2" in waiting
    approval.decide2(folder, "g2", "reviewer")
    carry_on(folder, dead, draws, attempts=dead.spender.used)
    assert approval.system(Ledger(folder / "ledger.jsonl").records())["weights"] == waiting["g2"]["weights"]


def test_the_first_generation_can_be_lost_too(tmp_path):
    folder = tmp_path / "run"
    dead, draws = lose(folder, lambda patch: patch.setattr(rsi.Run, "train", boom),
                       scale="tiny", seed=3, backend="memory")
    assert not (folder / "state.json").exists()
    report = recover.recover(folder, "tester")
    assert report["status"] == "abandoned" and report["generation"] == 1
    run, _ = carry_on(folder, dead, draws, attempts=0)
    assert run.state["generation"] == 2


def test_a_finished_generation_without_its_record_needs_an_explicit_yes(base, tmp_path):
    folder = copy(base, tmp_path)
    original = Ledger.append

    def append(self, kind, payload):
        if kind == "generation":
            raise Crash
        return original(self, kind, payload)

    dead, draws = lose(folder, lambda patch: patch.setattr(Ledger, "append", append))
    with pytest.raises(IntegrityError, match="seals it is missing"):
        recover.recover(folder, "tester")
    assert recover.recover(folder, "tester", accept_unsealed=True) == {"status": "sealed", "generation": 2}
    run = rsi.Run(folder, resume=True)
    assert run.used == dead.used and run.pool == dead.pool and run.state["streams"] == dead.state["streams"]
    assert run.state["generation"] == 2 and run.generation()["generation"] == 3
    record = next(r["payload"] for r in run.ledger.records()
                  if r["kind"] == "generation" and r["payload"]["generation"] == 2)
    assert record["recovered"] == {"by": "tester", "unsealed_checkpoint_accepted": True}


def test_recovery_can_itself_be_interrupted(base, tmp_path):
    a, b = copy(base, tmp_path / "a"), copy(base, tmp_path / "b")
    for folder in (a, b):
        lose(folder, lambda patch: patch.setattr(rsi.Run, "train", boom))
    recover.recover(a, "tester")
    original = Ledger.append_many

    def append_many(self, events, **kwargs):
        if any(kind == "generation" for kind, _ in events):
            raise Crash
        return original(self, events, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(Ledger, "append_many", append_many)
        with pytest.raises(Crash):
            recover.recover(b, "tester")
    assert (b / recover.BACKUP / "marker.json").exists()
    with pytest.raises(IntegrityError, match="incomplete"):
        rsi.Run(b, resume=True)
    assert recover.recover(b, "tester")["status"] == "abandoned"
    for name in ("used.json", "pool.json"):
        assert file_digest(a / name) == file_digest(b / name)
    x, y = (json.loads((f / "state.json").read_text()) for f in (a, b))
    assert {k: v for k, v in x.items() if k != "elapsed"} == {k: v for k, v in y.items() if k != "elapsed"}
    assert rsi.Run(b, resume=True).state["generation"] == 2


def test_recovery_refuses_what_it_cannot_vouch_for(base, tmp_path):
    folder = copy(base, tmp_path)
    ledger = file_digest(folder / "ledger.jsonl")
    assert recover.recover(folder, "tester")["status"] == "clean" and file_digest(folder / "ledger.jsonl") == ledger
    with pytest.raises(ValueError):
        recover.recover(folder, " ")
    lose(folder, lambda patch: patch.setattr(rsi.Run, "train", boom))
    ledger = file_digest(folder / "ledger.jsonl")
    with (folder / ".worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with pytest.raises(IntegrityError, match="still running"):
            recover.recover(folder, "tester")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(recover, "_pins", lambda: {"harness": "other"})
        with pytest.raises(IntegrityError, match="changed since"):
            recover.recover(folder, "tester")
    with pytest.MonkeyPatch.context() as patch:              # a replay that does not match the record
        original = rsi.Run.dream

        def dream(self, gen, genes, who):
            original(self, gen, {**genes, "dreams": genes["dreams"] + 1}, who)

        patch.setattr(rsi.Run, "dream", dream)
        with pytest.raises(IntegrityError, match="cannot be reproduced"):
            recover.recover(folder, "tester")
    sealed = (folder / "used.json").read_text()
    (folder / "used.json").write_text("{}")
    with pytest.raises(IntegrityError, match="do not match"):
        recover.recover(folder, "tester")
    (folder / "used.json").write_text(sealed)
    assert file_digest(folder / "ledger.jsonl") == ledger     # no refusal wrote anything
    assert recover.recover(folder, "tester")["status"] == "abandoned"


def test_neox_generation_is_replayed_exactly(tmp_path):
    folder = tmp_path / "run"
    rsi.Run(folder, scale="tiny", seed=2).run(generations=1)
    dead, draws = lose(folder, lambda patch: patch.setattr(rsi.Run, "save_state", boom))
    report = recover.recover(folder, "tester")
    assert report["practice_tasks_replayed"] and report["last_step"] == "certificate"
    run = rsi.Run(folder, resume=True)
    # The replay reaches at least as far as the lost generation did, and nothing it touched is left out.
    assert all(dead.used[d] <= run.used[d] for d in rsi.DOMAINS)
    assert run.state["streams"] == dead.state["streams"]
    assert run.spender.used == dead.spender.used == 2
