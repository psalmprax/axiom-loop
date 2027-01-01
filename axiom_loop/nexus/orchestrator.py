"""Run an immutable bounded 100-unit cross-project integration campaign."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from typing import Any

from . import contract
from .ledger import Ledger

PINS = {
    "axiom-loop": "91fe28bb09c20a22acb2413d4f656a30fd34bdf4",
    "axiom-gtc": "eed94a2069f0011530ac3030bf68c30ec777ab29",
    "non-neural-program-search": "e7ea2c7980ba1a5fe3870c3f57b2158ebc36cab7",
    "science": "c21bfb37d480104425bac447fd7571a894779f3b",
    "mag-grav": "5db5b2cf60a8163d654f2ae66f63d21e70e7e4fc",
}
TRACKS = (
    ("contract", 1, 16),
    ("ledger", 17, 32),
    ("geometry", 33, 48),
    ("quantum", 49, 68),
    ("discovery", 69, 84),
    ("metrology", 85, 100),
)
ROOT = Path(__file__).resolve().parents[2]
ARTIFACT_UNITS=set(range(57,68))
PIPELINE_PARENTS={45,46,79,80,83,100}
HEX = re.compile(r"[0-9a-f]{64}\Z")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(root), *args], timeout=25)


def pinned_roots(repo_root: Path) -> dict[str, str]:
    roots = {}
    for slug, revision in PINS.items():
        path = (repo_root / slug).resolve()
        if git(path, "rev-parse", "HEAD").decode().strip() != revision:
            raise ValueError(f"{slug}: checkout revision differs from frozen source pin")
        # Reject tracked changes and untracked nonignored files before loading source.
        if git(path, "status", "--porcelain", "--untracked-files=normal").strip():
            raise ValueError(f"{slug}: tracked checkout changes detected")
        roots[slug] = str(path)
    return roots


def source_record(source: dict, repos: dict[str, str]) -> dict:
    # Normalize adapter-facing names, not values. Never trust a reported digest.
    if not isinstance(source, dict):
        raise ValueError("invalid source record")
    repo = source.get("repository", source.get("repo"))
    revision = source.get("revision", source.get("commit"))
    path = source.get("path", source.get("file"))
    expected = source.get("sha256")
    if not isinstance(repo, str) or not isinstance(path, str) or not isinstance(expected, str):
        raise ValueError("incomplete source record")
    slug = repo.removeprefix("psalmprax/")
    if slug not in PINS or repo not in (slug, f"psalmprax/{slug}"):
        raise ValueError("repository not in frozen source registry")
    if revision != PINS[slug] or not HEX.fullmatch(expected):
        raise ValueError(f"{slug}: wrong pin/digest")
    if Path(path).is_absolute() or any(p in ("", ".", "..") for p in path.split("/")) or "\\" in path:
        raise ValueError("unsafe source path")
    home = Path(repos[slug]).resolve()
    local = (home / path).resolve()
    if not local.is_relative_to(home) or not local.is_file():
        raise ValueError(f"source unavailable {slug}:{path}")
    if file_sha(local) != expected or sha(git(home, "show", f"{revision}:{path}")) != expected:
        raise ValueError(f"source changed {slug}:{path}")
    return {"repository": f"psalmprax/{slug}", "revision":revision, "path":path,"sha256":expected}


def track_for(unit: int) -> str:
    for name, lo, hi in TRACKS:
        if lo <= unit <= hi:
            return name
    raise ValueError("unit IDs are exactly 1..100")


def verify_result(unit: int, result: dict, repos: dict[str, str]) -> dict:
    required = {"unit_id", "passed", "observed", "expected", "scope", "sources"}
    if not isinstance(result, dict) or not required <= result.keys() or result["unit_id"] != unit:
        raise ValueError("result schema or unit mismatch")
    if type(result["passed"]) is not bool or not isinstance(result["scope"], str) or not result["scope"]:
        raise ValueError("invalid verdict/scope")
    # Canonical serialization fails closed on floats/NaN or ambiguous objects.
    contract.canonical_bytes(result)
    if not isinstance(result["sources"], list):
        raise ValueError("sources not a list")
    records = []
    for src in result["sources"]:
        if unit<=32:
            # Local implementation tests are not claims about a prior Git tree.
            # Bind exact executable bytes, not a fictional published revision.
            local_name=track_for(unit)+".py"
            local_file=Path(__file__).parent/local_name
            if isinstance(src,str):
                if src not in (f"axiom_loop/nexus/{local_name}","Python stdlib sqlite3; isolated run-local database"):
                    raise ValueError("unrecognized local source label")
                if src.startswith("axiom_loop/"):
                    records.append({"local_module":local_name,"sha256":file_sha(local_file)})
            elif isinstance(src,dict) and src.get("path")==f"axiom_loop/nexus/{local_name}" and not src.get("revision") and not src.get("commit"):
                if src.get("sha256")!=file_sha(local_file):
                    raise ValueError("local implementation digest mismatch")
                records.append({"local_module":local_name,"sha256":file_sha(local_file)})
            else:
                records.append(source_record(src,repos))
        else:
            records.append(source_record(src,repos))
    linked = {k for k in ("problem", "candidate", "receipt") if k in result}
    if linked and linked != {"problem", "candidate", "receipt"}:
        raise ValueError("incomplete linked claim envelope")
    if linked:
        problem = contract.validate_problem(result["problem"])
        candidate = contract.validate_candidate(result["candidate"], problem)
        receipt = contract.validate_receipt(result["receipt"], problem, candidate)
        # Re-evaluate the exact provenance and cross-links; metadata is not proof.
        for env in (problem, candidate, receipt):
            for src in env.get("provenance", []):
                source_record(src, repos)
        source_record(candidate["producer"], repos)
        source_record(receipt["verifier"], repos)
        # A negative-control case can pass while a candidate is refused.
    return {"unit_id": unit, "expected_behavior_matched":result["passed"],
            "verified_source_count": len(records), "linked_envelope":bool(linked),
            "candidate_status":result["receipt"]["status"] if linked else "not_submitted",
            "scope":"coordinator verifies source identities, envelope linkage and adapter outcome; not a new independent scientific proof"}


def unit_worker(unit: int, repos: dict[str, str]) -> dict:
    module = importlib.import_module("." + track_for(unit), package=__package__)
    return module.run_case(unit, repos)


def _spawn(unit: int, repos: dict[str, str], timeout: int) -> tuple[dict, int]:
    start = time.monotonic_ns()
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
               MKL_NUM_THREADS="1", PYTHONHASHSEED="0", PYTHONDONTWRITEBYTECODE="1")
    cmd = [sys.executable, "-m", "axiom_loop.nexus.orchestrator",
           "--unit", str(unit), "--repos-json", json.dumps(repos, sort_keys=True)]
    p = subprocess.run(cmd, capture_output=True, timeout=timeout, cwd=ROOT, env=env)
    if p.returncode:
        raise RuntimeError(f"unit {unit} exited {p.returncode}: {p.stderr.decode(errors='replace')[-1600:]}")
    if len(p.stdout) > 20_000_000:
        raise ValueError("unit result exceeds 20 MB")
    # Workers reserve stdout for one JSON object. Unexpected logs fail closed.
    result = contract.parse_json(p.stdout)
    elapsed = (time.monotonic_ns()-start)//1_000_000
    return result, elapsed


def run(repo_root: Path, output: Path, *, artifacts: Path | None = None,
        workers: int = 6, timeout: int = 240, ids: list[int] | None = None) -> dict:
    if not 1 <= workers <= 6 or not 1 <= timeout <= 600:
        raise ValueError("bounded worker/timeout constraint")
    plan = list(range(1,101)) if ids is None else list(ids)
    if not plan or len(plan) != len(set(plan)) or any(not 1 <= i <= 100 for i in plan):
        raise ValueError("duplicate or invalid unit plan")
    repos = pinned_roots(repo_root)
    artifact_pins={}
    if ARTIFACT_UNITS.intersection(plan):
        if artifacts is None:
            raise ValueError("private artifact units 57–67 require --artifacts; use --profile core for other units")
        artifact_root=artifacts.resolve()
        artifact_pins=json.loads(Path(__file__).with_name("artifact-pins.json").read_text())
        for rel,want in artifact_pins.items():
            f=(artifact_root/rel).resolve()
            if not f.is_relative_to(artifact_root) or not f.is_file() or file_sha(f)!=want:
                raise ValueError(f"private artifact missing/changed: {rel}")
        repos["artifacts"] = str(artifact_root)
    output.mkdir(parents=True, exist_ok=True)
    source_dir = Path(__file__).parent
    implementation = {p.name:file_sha(p) for p in sorted(source_dir.iterdir()) if p.is_file() and p.suffix in (".py",".json")}
    manifest = {"schema": "axiom-nexus-run/1", "source_pins":PINS,
                "implementation": implementation, "units":plan,
                "timeout_seconds":timeout, "artifact_pins":artifact_pins,
                "workers":workers, "scope":"bounded integration validation, not automatic promotion"}
    mf = output/"manifest.json"
    mb = contract.canonical_bytes(manifest)
    if mf.exists() and mf.read_bytes() != mb:
        raise ValueError("run manifest changed; use a new run directory")
    if not mf.exists():
        mf.write_bytes(mb)
    dbpath = output/"ledger.sqlite"
    with Ledger(dbpath, budget=len(plan)*2) as l:
        for i in plan:
            spec = {"case":f"{track_for(i)}:{i}", "manifest_sha256":sha(mb)}
            l.register_unit(i,spec,1)
    def execute(i: int):
        name=track_for(i)
        worker=f"nexus-worker:{name}"
        with Ledger(dbpath) as l:
            state=l.get_unit(i)
            f=output/f"unit-{i:03d}.json"
            if state["state"]=="done":
                eid=state["result_evidence"]
                rec=l.db.execute("SELECT body FROM evidence WHERE evidence_id=?",(eid,)).fetchone()
                if rec is None:
                    raise RuntimeError("completed unit evidence missing")
                row=json.loads(rec["body"])["payload"]
                check=verify_result(i,row["result"],repos)
                if check!=row["check"]:
                    raise ValueError("cached unit verification differs")
                # Completion and evidence are atomic; recover projection after a crash.
                l.verify_evidence(eid,"nexus-coordinator:source-and-schema","pass" if row["result"]["passed"] else "fail",check)
                row["evidence_id"]=eid
                exact=contract.canonical_bytes(row)
                if f.exists() and f.read_bytes()!=exact:
                    raise ValueError("cached artifact differs from immutable ledger")
                if not f.exists():
                    temp=f.with_suffix(".tmp")
                    temp.write_bytes(exact);temp.replace(f)
                return row
            c=l.claim(i,worker,(timeout+90)*1000)
            fence=c["fence"]
            l.charge(i,worker,fence,"case-execution",1)
            try:
                payload,elapsed=_spawn(i,repos,timeout)
                check=verify_result(i,payload,repos)
                row={"unit_id":i,"track":name,"result":payload,
                     "check":check,"elapsed_ms":elapsed, "status":"pass" if payload["passed"] else "failed"}
                eid=l.finish(i,worker,fence,row,sources=[])
                l.verify_evidence(eid,"nexus-coordinator:source-and-schema","pass" if payload["passed"] else "fail",check)
                row["evidence_id"]=eid
                tmp=f.with_suffix(".tmp")
                tmp.write_bytes(contract.canonical_bytes(row));tmp.replace(f)
                return row
            except Exception:
                # The consumed work unit remains charged; any retry needs a new fence.
                try:l.release(i,worker,fence)
                except Exception:pass
                raise
    results=[];failures=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        future={pool.submit(execute,i):i for i in plan}
        for fut in concurrent.futures.as_completed(future):
            i=future[fut]
            try:
                row=fut.result();results.append(row)
                print(f"{i:03d} {row['track']} {row['status']}",flush=True)
            except Exception as exc:
                failures.append({"unit_id":i,"error":str(exc)[:2000]})
                print(f"{i:03d} {track_for(i)} ERROR {str(exc)[:180]}",file=sys.stderr,flush=True)
    pipeline_summary={"status":"not_requested","scope":"subset does not contain every pipeline prerequisite"}
    if PIPELINE_PARENTS<=set(plan) and not failures and all(r["status"]=="pass" for r in results):
        from .pipeline import execute as run_pipeline
        try:
            composed=run_pipeline(repos,output)
            # All parent references refer to verified, immutable saved unit results.
            parent_ids=[r["evidence_id"] for r in results if r["unit_id"] in PIPELINE_PARENTS]
            with Ledger(dbpath) as l:
                if not all(l.accepted(eid) for eid in parent_ids):
                    raise ValueError("pipeline parent evidence not accepted")
                eid=l.evidence("nexus-pipeline:compose",composed,sources=parent_ids)
                l.verify_evidence(eid,"nexus-coordinator:source-and-schema","pass" if composed["passed"] else "fail",
                    {"scope":"composed evidence and typed crosslinks; scientific validity only within verified finite domain",
                     "parent_evidence_ids":sorted(parent_ids),"passed":composed["passed"]})
            content=contract.canonical_bytes(composed)
            f=output/"pipeline.json"
            if f.exists() and f.read_bytes()!=content:
                raise ValueError("pipeline result changed from previous execution")
            if not f.exists():f.write_bytes(content)
            pipeline_summary={"status":"pass" if composed["passed"] else "failed",
                              "evidence_id":eid,"sha256":sha(content),"scope":composed["scope"],
                              "quantum_transfers":len(composed["quantum_transfers"]),
                              "nonquantum_transfers":1,"training_examples":len(composed["feedback"]["training"]),
                              "quarantined_examples":len(composed["feedback"]["quarantine"])}
        except Exception as exc:
            pipeline_summary={"status":"failed","error":str(exc)[:2000]}
    with Ledger(dbpath) as l:
        audit=l.audit()
        tip=l.tip()
        budget=l.totals()
    results.sort(key=lambda r:r["unit_id"]);failures.sort(key=lambda r:r["unit_id"])
    summary={"manifest_sha256":sha(mb),"planned":len(plan),"completed":len(results),
             "passed":sum(r["status"]=="pass" for r in results),
             "failed":len(failures)+sum(r["status"]!="pass" for r in results),
             "failures":failures,"units":[{"unit_id":r["unit_id"],"track":r["track"],"status":r["status"],"evidence_id":r["evidence_id"],"elapsed_ms":r["elapsed_ms"],"check":r["check"]} for r in results],"budget":budget,"ledger_tip":tip,
             "ledger_audit":audit,"pipeline":pipeline_summary,
             "scope":"finite test units, not number of AI agents nor benchmark promotion"}
    (output/"report.json").write_bytes(contract.canonical_bytes(summary))
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root",type=Path)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--artifacts",type=Path)
    parser.add_argument("--workers",type=int,default=6)
    parser.add_argument("--timeout",type=int,default=240)
    parser.add_argument("--ids",type=str,help="comma-separated explicit test IDs for bounded subset")
    parser.add_argument("--profile",choices=("full","core"),default="full",help="core omits 11 private-artifact cases explicitly")
    parser.add_argument("--unit",type=int,help=argparse.SUPPRESS)
    parser.add_argument("--repos-json",type=str,help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.unit is not None:
        result=unit_worker(args.unit,json.loads(args.repos_json))
        sys.stdout.buffer.write(contract.canonical_bytes(result))
        return
    if args.repo_root is None or args.out is None:
        parser.error("--repo-root and --out are required")
    if args.ids is not None and args.profile!="full":parser.error("--ids and --profile core are mutually exclusive")
    ids=([i for i in range(1,101) if i not in ARTIFACT_UNITS] if args.profile=="core" else
         None if args.ids is None else [int(v) for v in args.ids.split(",")])
    result=run(args.repo_root,args.out,artifacts=args.artifacts,workers=args.workers,timeout=args.timeout,ids=ids)
    print(json.dumps({k:result[k] for k in ("planned","completed","passed","failed","ledger_tip","pipeline")},sort_keys=True))
    raise SystemExit(0 if result["failed"]==0 and result["completed"]==result["planned"] and result["pipeline"]["status"]!="failed" else 1)

if __name__=="__main__":
    main()
