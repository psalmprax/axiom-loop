"""AXIOM-NEXUS R6: bounded mutually exclusive study execution and evidence.

The analytical rank space is not the number of executed candidates or agents.
Only separately verified study results are recorded. No benchmark promotion.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from . import contract as c
from .ledger import Ledger
from .admission_r5 import audited_snapshot
from .orchestrator import PINS,pinned_roots,source_record,file_sha

TRACKS={602:"partition_r6",603:"geometry_r6",604:"quantum_r6",605:"learning_r6",606:"stem_r6",607:"complete_r6",608:"geometry_transfer_r6"}
PRIVATE={604,607}
HISTORICAL={605}
HISTORICAL_PINS={"r4_learning_loop":"ef619728b420ac311080df567c71839817da01ba"}
DEPENDENT={608:{602,603}}
PRIVATE_PINS={604:"r6-quantum-artifact-pins.json",607:"r6-complete-artifact-pins.json"}
ROOT=Path(__file__).resolve().parents[2]

def _source(src,repos,implementation,unit=None):
    if not isinstance(src,dict):
        raise ValueError("study source must be a mapping")
    if "repository" in src or "repo" in src:
        historical={"psalmprax/axiom-loop":"r4_learning_loop"}
        role=historical.get(src.get("repository"))
        if unit in HISTORICAL and role and src.get("revision")==HISTORICAL_PINS[role]:
            root=Path(repos[role]).resolve();rel=src.get("path")
            if not isinstance(rel,str) or not rel or Path(rel).is_absolute() or any(p in ("",".","..")for p in rel.split("/")) or "\\" in rel:
                raise ValueError("unsafe historic source")
            f=(root/rel).resolve()
            if not f.is_relative_to(root) or not f.is_file() or file_sha(f)!=src.get("sha256"):
                raise ValueError("historic source digest mismatch")
            raw=subprocess.check_output(["git","-C",str(root),"show",HISTORICAL_PINS[role]+":"+rel],timeout=30)
            if hashlib.sha256(raw).hexdigest()!=src["sha256"]:raise ValueError("historic committed bytes mismatch")
            return {**src,"role":"immutable historic model evaluation"}
        return source_record(src,repos)
    path=src.get("path")
    if not isinstance(path,str) or not path.startswith("axiom_loop/nexus/"):
        raise ValueError("unapproved local source")
    rel=path.removeprefix("axiom_loop/nexus/")
    if rel not in implementation or implementation[rel]!=src.get("sha256"):
        raise ValueError("local implementation digest mismatch")
    return {"local_module":rel,"sha256":implementation[rel]}

def artifact_output_manifest(path):
    if not path.exists():return {}
    manifest={};size=0
    for f in sorted(path.rglob("*")):
        if f.is_symlink():raise ValueError("study output symlink")
        if f.is_file():
            size+=f.stat().st_size
            if len(manifest)>=2000 or size>500_000_000:raise ValueError("study artifact budget exceeded")
            manifest[f.relative_to(path).as_posix()]=file_sha(f)
    return manifest

def verify_study(unit,result,repos,implementation):
    if not isinstance(result,dict) or type(result.get("passed")) is not bool or not isinstance(result.get("scope"),str) or not result["scope"]:
        raise ValueError("study verdict/scope")
    if type(result.get("sources")) is not list:
        raise ValueError("study source list absent")
    c.canonical_bytes(result)
    sources=[_source(s,repos,implementation,unit)for s in result["sources"]]
    linked=0
    def walk(v):
        nonlocal linked
        if isinstance(v,dict):
            keys=("problem","candidate","receipt")
            if all(isinstance(v.get(k),dict) and v[k].get("schema")==c.SCHEMA for k in keys):
                p=c.validate_problem(v["problem"])
                a=c.validate_candidate(v["candidate"],p)
                r=c.validate_receipt(v["receipt"],p,a)
                for envelope in (p,a,r):
                    for prov in envelope["provenance"]:source_record(prov,repos)
                source_record(a["producer"],repos);source_record(r["verifier"],repos)
                linked+=1
            for value in v.values():walk(value)
        elif isinstance(v,list):
            for value in v:walk(value)
    walk(result)
    if not sources:
        raise ValueError("study must bind at least one source")
    # Optional independent re-verifier runs against the serialized result,
    # never the in-memory proposal. Each specialist supplies test controls.
    mod=importlib.import_module("." + TRACKS[unit],package=__package__)
    checker=getattr(mod,"verify_study_result",None)
    separate_check = None
    if checker is not None:
        verdict=checker(result,repos)
        if verdict is not True and not (isinstance(verdict,dict) and verdict.get("passed") is True):
            raise ValueError("specialist result replay failed")
        c.canonical_bytes(verdict)
        separate_check=verdict
    return {"source_count":len(sources),"linked_contracts":linked,"specialist_replay":separate_check,
            "passed":result["passed"],"scope":
            "coordinator checks provenance, contract links and evidence custody, not universal scientific superiority"}

def worker(unit,repos):
    name=TRACKS[unit]
    # Study stdout may contain progress; reserve stdout for canonical receipt.
    with contextlib.redirect_stdout(sys.stderr):
        result=importlib.import_module("."+name,package=__package__).run_study(repos)
        path=Path(__file__).with_name(name+".py")
        local={"path":"axiom_loop/nexus/"+path.name,"sha256":file_sha(path)}
        if local not in result["sources"]:result["sources"].append(local)
    sys.stdout.buffer.write(c.canonical_bytes(result))

def _spawn(unit,repos,timeout):
    start=time.monotonic_ns()
    env=dict(os.environ,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",PYTHONHASHSEED="0",PYTHONDONTWRITEBYTECODE="1")
    proc=subprocess.run([sys.executable,"-m","axiom_loop.nexus.r6_orchestrator",
                         "--worker",str(unit),"--repos-json",json.dumps(repos,sort_keys=True)],
                         cwd=ROOT,env=env,capture_output=True,timeout=timeout)
    if proc.returncode:
        raise RuntimeError(f"study {unit} exited {proc.returncode}: {proc.stderr.decode(errors='replace')[-2500:]}")
    if len(proc.stdout)>20_000_000:raise ValueError("study receipt size cap")
    return c.parse_json(proc.stdout),(time.monotonic_ns()-start)//1_000_000

def run(repo_root:Path,out:Path,*,artifacts:Path|None=None,profile="public",workers=6,timeout=600,study_ids=None):
    if not 1<=workers<=6 or not 1<=timeout<=900:raise ValueError("worker/timeout bound")
    if profile not in ("public","full"):raise ValueError("profile")
    ids=([i for i in TRACKS if i not in PRIVATE|HISTORICAL] if profile=="public" else list(TRACKS)) if study_ids is None else list(study_ids)
    if not ids or len(ids)!=len(set(ids)) or any(i not in TRACKS for i in ids):raise ValueError("study plan")
    for child,parents in DEPENDENT.items():
        if child in ids and not parents<=set(ids):raise ValueError("dependent study requires all parent units")
    repos=pinned_roots(repo_root)
    historical={}
    if HISTORICAL.intersection(ids):
        for role,revision in HISTORICAL_PINS.items():
            root=(repo_root/role).resolve()
            actual=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],timeout=30).decode().strip()
            if actual!=revision or subprocess.check_output(["git","-C",str(root),"status","--porcelain"],timeout=30).strip():
                raise ValueError("historic checkout must be clean and pinned: "+role)
            repos[role]=str(root)
            historical[role]=revision
    artifact_hashes={}
    if PRIVATE.intersection(ids):
        if artifacts is None:raise ValueError("private quantum study requires authorized --artifacts directory")
        ar=artifacts.resolve()
        if not ar.is_dir():raise ValueError("artifact directory missing")
        # Freeze exact previously authorized inputs, never trust caller-computed IDs.
        for unit in sorted(PRIVATE.intersection(ids)):
            pins=json.loads(Path(__file__).with_name(PRIVATE_PINS[unit]).read_text())
            for k,v in pins.items():
                if k in artifact_hashes and artifact_hashes[k]!=v:raise ValueError("private pin conflict")
                artifact_hashes[k]=v
        for rel,want in artifact_hashes.items():
            f=(ar/rel).resolve()
            if not f.is_relative_to(ar) or not f.is_file() or file_sha(f)!=want:
                raise ValueError(f"private study artifact missing or changed: {rel}")
        repos["artifacts"]=str(ar)
    out.mkdir(parents=True,exist_ok=True)
    source_dir=Path(__file__).parent
    implementation={p.name:file_sha(p)for p in sorted(source_dir.iterdir())if p.is_file() and p.suffix in (".py",".json",".cpp",".gz")}
    mf={"schema":"axiom-nexus-r6-run/1","source_pins":PINS,"implementation":implementation,
        "tracks":{str(i):TRACKS[i]for i in ids},"dependencies":{str(i):sorted(DEPENDENT.get(i,set()))for i in ids},"artifacts":artifact_hashes,"historical_pins":historical,
        "timeout_seconds":timeout,"workers":workers,"scope":"bounded studies; nonpromoting"}
    mb=c.canonical_bytes(mf);file=out/"manifest.json"
    if file.exists() and file.read_bytes()!=mb:raise ValueError("manifest changed; use a fresh output")
    if not file.exists():file.write_bytes(mb)
    db=out/"ledger.sqlite"
    with Ledger(db,budget=len(ids)*2)as l:
        for i in ids:l.register_unit(i,{"study":TRACKS[i],"manifest":hashlib.sha256(mb).hexdigest()},1)

    def one(i):
        worker_name="nexus-r6-worker:"+TRACKS[i];file=out/f"study-{i}.json"
        study_output=(out/"study-artifacts"/TRACKS[i]).resolve()
        study_output.mkdir(parents=True,exist_ok=True)
        study_repos={**repos,"study_output":str(study_output),"r6_results_dir":str(out.resolve()),"r6_learning_results":str((out/"study-artifacts/learning_r6").resolve())}
        with Ledger(db)as l:
            parent_ids=[]
            for pid in sorted(DEPENDENT.get(i,set())):
                parent=l.get_unit(pid)
                if parent["state"]!="done" or not audited_snapshot(db,l.tip())["accepted"].get(parent["result_evidence"],False):
                    raise ValueError("dependent study parent unaccepted")
                eid=parent["result_evidence"]
                rec=l.db.execute("SELECT body FROM evidence WHERE evidence_id=?",(eid,)).fetchone()
                if rec is None:raise ValueError("parent evidence missing")
                parent_row=json.loads(rec["body"])["payload"]
                actual=artifact_output_manifest(out/"study-artifacts"/TRACKS[pid])
                if actual!=parent_row["artifact_outputs"]:raise ValueError("parent artifact content changed")
                expected=c.canonical_bytes({**parent_row,"evidence_id":eid})
                if (out/f"study-{pid}.json").read_bytes()!=expected:raise ValueError("parent receipt content changed")
                parent_ids.append(eid)
            state=l.get_unit(i)
            if state["state"]=="done":
                eid=state["result_evidence"]
                ev=l.db.execute("SELECT body FROM evidence WHERE evidence_id=?",(eid,)).fetchone()
                if ev is None:raise ValueError("committed evidence missing")
                body=json.loads(ev["body"]);row=body["payload"]
                if body["sources"]!=sorted(parent_ids):raise ValueError("dependent study ancestry mismatch")
                check=verify_study(i,row["result"],study_repos,implementation)
                if row["check"]!=check:raise ValueError("stored study verification differs")
                if row["artifact_outputs"]!=artifact_output_manifest(study_output):
                    raise ValueError("study output artifacts changed")
                l.verify_evidence(eid,"nexus-r6-coordinator","pass" if row["result"]["passed"] else "fail",check)
                row["evidence_id"]=eid
                exact=c.canonical_bytes(row)
                if file.exists() and file.read_bytes()!=exact:raise ValueError("study artifact changed from ledger")
                if not file.exists():file.write_bytes(exact)
                return row
            claim=l.claim(i,worker_name,(timeout+90)*1000);fence=claim["fence"]
            l.charge(i,worker_name,fence,"study-execution",1)
            try:
                result,elapsed=_spawn(i,study_repos,timeout)
                if parent_ids and sorted(result.get("parent_evidence_ids",[]))!=sorted(parent_ids):
                    raise ValueError("dependent study result parent linkage mismatch")
                check=verify_study(i,result,study_repos,implementation)
                row={"unit_id":i,"study":TRACKS[i],"elapsed_ms":elapsed,"result":result,"check":check,
                     "artifact_outputs":artifact_output_manifest(study_output)}
                eid=l.finish(i,worker_name,fence,row,sources=parent_ids)
                l.verify_evidence(eid,"nexus-r6-coordinator","pass" if result["passed"] else "fail",check)
                row["evidence_id"]=eid
                f=file.with_suffix(".tmp");f.write_bytes(c.canonical_bytes(row));f.replace(file)
                return row
            except Exception:
                try:l.release(i,worker_name,fence)
                except Exception:pass
                raise
    results=[];failed=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers)as pool:
        futures={pool.submit(one,i):i for i in ids if i not in DEPENDENT}
        for fut in concurrent.futures.as_completed(futures):
            i=futures[fut]
            try:
                row=fut.result();results.append(row)
                print(f"{i} {TRACKS[i]} {'pass' if row['result']['passed'] else 'failed'}",flush=True)
            except Exception as exc:
                failed.append({"unit_id":i,"study":TRACKS[i],"error":str(exc)[:2600]})
                print(f"{i} {TRACKS[i]} ERROR {str(exc)[-400:]}",file=sys.stderr,flush=True)
    for i in ids:
        if i not in DEPENDENT:continue
        try:
            row=one(i);results.append(row)
            print(f"{i} {TRACKS[i]} {'pass' if row['result']['passed'] else 'failed'}",flush=True)
        except Exception as exc:
            failed.append({"unit_id":i,"study":TRACKS[i],"error":str(exc)[:2600]})
            print(f"{i} {TRACKS[i]} ERROR {str(exc)[-400:]}",file=sys.stderr,flush=True)
    results.sort(key=lambda r:r["unit_id"]);failed.sort(key=lambda r:r["unit_id"])
    with Ledger(db)as l:
        tip=l.tip();audit=l.audit(anchor=tip)
    snap=audited_snapshot(db,tip)
    for row in results:
        if row["result"]["passed"] and not snap["accepted"].get(row["evidence_id"],False):
            failed.append({"unit_id":row["unit_id"],"study":row["study"],"error":"transitive admission refused"})
    summary={"manifest_sha256":hashlib.sha256(mb).hexdigest(),"planned":len(ids),"completed":len(results),
        "passed":sum(r["result"]["passed"] and snap["accepted"].get(r["evidence_id"],False) for r in results),"failed":len(failed)+sum(not r["result"]["passed"]for r in results),
        "errors":failed,"ledger_tip":tip,"ledger_audit":audit,
        "tracks":[{"unit_id":r["unit_id"],"study":r["study"],"elapsed_ms":r["elapsed_ms"],"evidence_id":r["evidence_id"],"check":r["check"]}for r in results],
        "scope":"Actual bounded executed studies; analytical partition counts are separately labelled. No automatic promotion."}
    (out/"report.json").write_bytes(c.canonical_bytes(summary))
    return summary

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root",type=Path)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--artifacts",type=Path)
    parser.add_argument("--profile",choices=("public","full"),default="public")
    parser.add_argument("--workers",type=int,default=6)
    parser.add_argument("--timeout",type=int,default=600)
    parser.add_argument("--studies",type=str)
    parser.add_argument("--worker",type=int,help=argparse.SUPPRESS)
    parser.add_argument("--repos-json",help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.worker is not None:
        worker(args.worker,json.loads(args.repos_json));return
    if args.repo_root is None or args.out is None:parser.error("--repo-root and --out required")
    result=run(args.repo_root,args.out,artifacts=args.artifacts,profile=args.profile,workers=args.workers,
               timeout=args.timeout,study_ids=None if args.studies is None else [int(v)for v in args.studies.split(",")])
    print(json.dumps({k:result[k]for k in ("planned","completed","passed","failed","ledger_tip")},sort_keys=True))
    raise SystemExit(0 if not result["failed"] and result["completed"]==result["planned"] else 1)

if __name__=="__main__":
    main()
