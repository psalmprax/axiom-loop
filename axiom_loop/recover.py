"""Close a generation that a crash left half done, so the run can be resumed.

    python -m axiom_loop.recover RUN --by NAME
    python -m axiom_loop.rsi --workdir RUN --resume --generations N

The loop refuses to resume a run whose ledger ends inside a generation, because a second
attempt could draw the same test tasks again. This tool makes the interruption explicit
instead. Starting from the last sealed checkpoint it

- replays, with the run's own pinned code, every task draw the lost generation made or could
  have made, including the practice tasks, and marks all of them as used for good;
- compares what the replay records with what the lost generation recorded, and refuses to
  continue if they differ;
- burns the certificate attempt if the generation had opened one without recording a verdict;
- keeps what the ledger already made binding (a certificate verdict, a promotion, a system
  waiting for sign-off) and discards the rest of the generation's learning;
- seals a new checkpoint under a "generation" record marked as abandoned.

The loop's own files are not touched: this module is not part of the pinned harness and
works only on runs whose pins match the code it is run with.
"""
from __future__ import annotations

import argparse
import copy
import fcntl
import json
import os
import shutil
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from . import approval as A
from . import cert, rsi
from .core import FilePin, IntegrityError, Ledger, VerifierPin, file_digest

FILES = ("pool.json", "used.json", "state.json")
QUIET = {"resume", "done", "approval", "promote", "rejection"}     # never written inside a generation's work
BACKUP = "recover.bak"


def _pins() -> dict:
    pins = {n: VerifierPin.create(n, m.ROOT, m.PIN_FILES).record() for n, m in rsi.DOMAINS.items()}
    pins["harness"] = FilePin.create("axiom-loop", rsi.ROOT, rsi.HARNESS_FILES).record()
    return json.loads(json.dumps(pins))


def _initial(card: dict) -> tuple[dict, dict, dict]:
    """The state a run starts from. Nothing has been saved yet when its first generation is lost."""
    state = {"generation": 0, "parent": None, "genes": dict(card["genes"]), "streams": {}, "alpha_used": 0,
             "edits": {}, "audit": {d: {"accepted": 0, "wrong": 0} for d in rsi.DOMAINS}, "elapsed": 0.0}
    return state, {**{d: {} for d in rsi.DOMAINS}, "self": {}}, {d: [] for d in rsi.DOMAINS}


def _read(folder: Path, seal: dict | None):
    """The three checkpoint files, if they are all present and, when a seal is given, match it."""
    if not all((folder / name).is_file() for name in FILES):
        return None
    if seal is not None and any(file_digest(folder / name) != seal.get(name) for name in FILES):
        return None
    try:
        state, pool, used = (json.loads((folder / name).read_text()) for name in ("state.json", "pool.json", "used.json"))
    except ValueError:
        return None
    return state, pool, used


def _write(folder: Path, state: dict, pool: dict, used: dict) -> dict:
    seal = {}
    for name, obj in (("pool.json", pool), ("used.json", used), ("state.json", state)):
        tmp = folder / (name + ".tmp")
        tmp.write_text(json.dumps(obj))
        seal[name] = file_digest(tmp)
        os.replace(tmp, folder / name)
    return seal


def _shadow(directory: Path, scratch: Path, lines: list[str], card: dict, state, pool, used):
    """A Run object over copies of the sealed state. It reads the run's models, writes only to scratch."""
    (scratch / "ledger.jsonl").write_text("".join(line + "\n" for line in lines))
    run = rsi.Run.__new__(rsi.Run)
    run.dir, run.ledger = directory, Ledger(scratch / "ledger.jsonl")
    run.arm, run.seed, run.approval = card["arm"], card["seed"], card["approval"]
    run.backend = card.get("backend", "neox")
    run.p = rsi.SCALES[card["scale"]]
    run.budget = run.p["budget"]
    run.state, run.pool = copy.deepcopy(state), copy.deepcopy(pool)
    run.used = {d: set(v) for d, v in used.items()}
    run.scorers = {}
    run.t0 = time.time()
    return run


def _replay(directory: Path, records: list[dict], lines: list[str], first: int, start: int, card: dict,
            sealed, gen: int) -> tuple[dict, dict, bool]:
    """Every draw generation `gen` made or could have made, by the pinned code, in the pinned order."""
    state, pool, used = sealed
    mine = [r for r in records[first:] if r["payload"].get("generation") == gen]
    collected = next((r["payload"] for r in mine if r["kind"] == "collect"), None)
    dreamt = [r["payload"] for r in mine if r["kind"] == "dream"]
    screen = next((r["payload"] for r in mine if r["kind"] == "screen"), None)
    verdict = next((r["payload"] for r in mine if r["kind"] == "certificate"), None)
    genes, parent = state["genes"], state["parent"]
    systems = []
    for cut in range(first, start - 1, -1):        # a sign-off may have arrived just before or just after the start
        cur = A.system(records[:cut])
        if cur not in systems:
            systems.append(cur)
    with TemporaryDirectory() as work:
        for attempt, cur in enumerate(systems):
            (Path(work) / str(attempt)).mkdir()
            run = _shadow(directory, Path(work) / str(attempt), lines[:first], card, state, pool, used)
            try:
                if dreamt:                         # practice tasks depend on what the collect step found
                    run.collect(gen, {"weights": cur["weights"], "rules": cur["rules"]}, genes["tasks"])
                    if run.ledger.records()[-1]["payload"] != collected:
                        continue
                    run.dream(gen, genes, "c0")
                    edit = None
                    if run.arm == "self" and gen % run.p["gene_every"] == 0:
                        edit = run.choose_edit(gen, genes, parent)
                    if edit and edit.startswith(("dreams", "stretch")):
                        run.dream(gen, rsi.apply_edit(genes, edit), "c1")
                    again = [r["payload"] for r in run.ledger.records()[first:] if r["kind"] == "dream"]
                    if again[:len(dreamt)] != dreamt:
                        continue
                else:
                    for dom in rsi.DOMAINS:
                        run.fresh(dom, genes["tasks"], "collect")
                for dom in rsi.DOMAINS:
                    run.fresh(dom, run.p["dev"], "dev")
                if screen and screen["tested"]:
                    batches = run.p["max_batches"]
                    if verdict and verdict["by_domain"]:   # a recorded verdict says how many batches were drawn
                        batches = max(-(-d["pairs"] // run.p["batch"]) for d in verdict["by_domain"].values())
                    for _ in range(batches):
                        for dom in rsi.DOMAINS:
                            run.fresh(dom, run.p["batch"], "gate")
                return run.state["streams"], {d: sorted(v) for d, v in run.used.items()}, bool(dreamt)
            finally:
                for scorer in run.scorers.values():
                    scorer.close()
    raise IntegrityError("the lost generation cannot be reproduced from its checkpoint; "
                         "refusing to guess which tasks it saw")


def recover(directory: str | Path, by: str, accept_unsealed: bool = False) -> dict:
    directory = Path(directory)
    if not by.strip():
        raise ValueError("a recovery needs the name of the person running it")
    if not (directory / "ledger.jsonl").is_file():
        raise ValueError("missing run ledger")
    with (directory / ".worker.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise IntegrityError("a worker is still running in this folder") from None
        return _recover(directory, by, accept_unsealed)


def _recover(directory: Path, by: str, accept_unsealed: bool) -> dict:
    ledger = Ledger(directory / "ledger.jsonl")
    records = ledger.records()
    lines = [line for line in (directory / "ledger.jsonl").read_text().splitlines() if line.strip()]
    if not records or records[0]["kind"] != "pins" or records[0]["payload"] != _pins():
        raise IntegrityError("verifiers or loop code changed since this run started")
    index = next(i for i, r in enumerate(records) if r["kind"] == "operator_card")
    card = records[index]["payload"]
    last = next((i for i in reversed(range(len(records))) if records[i]["kind"] == "generation"), None)
    start = (index if last is None else last) + 1
    first = next((i for i in range(start, len(records)) if records[i]["kind"] not in QUIET), None)
    backup = directory / BACKUP
    if first is None:
        if last is not None:
            rsi.checkpoint(directory, records)
        shutil.rmtree(backup, ignore_errors=True)
        return {"status": "clean", "generation": records[last]["payload"]["generation"] if last is not None else 0}
    seal = None if last is None else records[last]["payload"].get("checkpoint", {})
    done = 0 if last is None else records[last]["payload"]["generation"]
    gen = done + 1
    marker = json.loads((backup / "marker.json").read_text()) if (backup / "marker.json").is_file() else None
    if marker is not None and marker != {"seal": seal, "generation": gen}:
        raise IntegrityError("an earlier recovery of a different generation was left unfinished")
    disk = _read(directory, None)
    if last is None:
        sealed = _initial(card) if marker is not None or disk is None else None
    else:
        sealed = _read(directory, seal) or (_read(backup, seal) if marker is not None else None)
    attempts = [r["payload"]["k"] for r in records if r["kind"] == "certificate"]
    if attempts != list(range(1, len(attempts) + 1)):
        raise IntegrityError("certificate attempts are not numbered in order")
    mine = [r for r in records[first:] if r["payload"].get("generation") == gen]
    screen = next((r["payload"] for r in mine if r["kind"] == "screen"), None)
    verdict = next((r["payload"] for r in mine if r["kind"] == "certificate"), None)
    promoted = any(r["kind"] == "promote" and r["payload"].get("by") == "gate" for r in mine)
    if sealed is None:
        # The generation wrote its checkpoint but not the record that seals it.
        if (disk is None or disk[0].get("generation") != gen or screen is None
                or disk[0].get("alpha_used") != len(attempts)):
            raise IntegrityError("checkpoint files do not match the ledger; restore a backup or start a new run")
        if not accept_unsealed:
            raise IntegrityError(f"generation {gen} finished and wrote its checkpoint, but the ledger record that "
                                 "seals it is missing; pass accept_unsealed to seal the files as they are")
        payload = {"generation": gen, "edit": screen["edit"], "edit_taken": screen["edit_taken"],
                   "saved_on_dev": screen["saved_on_dev"], "test": verdict["status"] if verdict else "not promising",
                   "adopted": promoted, "elapsed": disk[0]["elapsed"],
                   "recovered": {"by": by, "unsealed_checkpoint_accepted": True},
                   "checkpoint": {name: file_digest(directory / name) for name in FILES}}
        ledger.append_many([("generation", payload)], expected_head=ledger.head)
        rsi.checkpoint(directory, ledger.records())
        return {"status": "sealed", "generation": gen}
    state, pool, used = sealed
    if state["generation"] != done or state["alpha_used"] != sum(r["kind"] == "certificate" for r in records[:first]):
        raise IntegrityError("checkpoint and certificate history disagree")
    streams, burned, replayed = _replay(directory, records, lines, first, start, card, sealed, gen)
    events = []
    opened = bool(screen and screen["tested"]) and verdict is None
    if opened:                                     # tasks were shown to both systems, no verdict was recorded
        k, alpha = cert.AlphaSpender(card["alpha"], len(attempts)).next()
        test = cert.Test("A", "candidate", "current", k, alpha)
        test.status = "interrupted"
        events.append(("certificate", {"generation": gen, **test.record(), "solved": {}}))
        attempts.append(k)
    lost = max(0.0, max(r["time"] for r in records[first:] if r["kind"] not in QUIET) - records[first - 1]["time"])
    after = copy.deepcopy(state)
    after.update(generation=gen, streams=streams, alpha_used=len(attempts), elapsed=state["elapsed"] + lost)
    kept = sorted({r["kind"] for r in mine if r["kind"] in ("certificate", "promote", "pending")})
    summary = {"by": by, "records": sum(r["kind"] not in QUIET for r in records[first:]),
               "last_step": next(r["kind"] for r in reversed(records) if r["kind"] not in QUIET),
               "draws_burned": {d: len(burned[d]) - len(used[d]) for d in burned},
               "practice_tasks_replayed": replayed, "certificate_attempt_burned": attempts[-1] if opened else None,
               "kept": kept, "seconds_lost": lost}
    backup.mkdir(exist_ok=True)
    if marker is None:
        if last is not None:
            for name in FILES:
                shutil.copy2(directory / name, backup / name)
        (backup / "marker.json").write_text(json.dumps({"seal": seal, "generation": gen}))
    new_seal = _write(directory, after, pool, burned)
    payload = {"generation": gen, "edit": None, "edit_taken": False, "saved_on_dev": {}, "test": "abandoned",
               "adopted": promoted, "elapsed": after["elapsed"], "abandoned": summary, "checkpoint": new_seal}
    ledger.append_many(events + [("generation", payload)], expected_head=ledger.head)
    rsi.checkpoint(directory, ledger.records())
    shutil.rmtree(backup)
    return {"status": "abandoned", "generation": gen, **summary}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("directory", type=Path)
    p.add_argument("--by", required=True, help="who is running the recovery, recorded in the ledger")
    p.add_argument("--accept-unsealed", action="store_true",
                   help="seal a checkpoint that a finished generation wrote without its ledger record")
    a = p.parse_args()
    try:
        print(json.dumps(recover(a.directory, a.by, a.accept_unsealed)))
    except (IntegrityError, ValueError) as error:
        p.error(str(error))


if __name__ == "__main__":
    main()
