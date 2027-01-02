"""Copy-on-write, proof-replayed scientific optimizer lineage (R10).
Preserve exact R9 state and audit evidence; no autonomous source changes.
"""
from __future__ import annotations
from pathlib import Path
from contextlib import contextmanager
import argparse,fcntl,hashlib,json,os,re,shutil,tempfile
from axiom_loop.nexusq import scientific_dispatch as router
from axiom_loop.nexusq import scientific_portfolio as portfolio

SCHEMA="nexus.scientific.lineage.v1"
RESULT="nexus.scientific.lineage-result.v1"
BASE_COMMIT="cde344e87304d06e7a8400c5f195ff4e5f42dbaa"
PINS={"portfolio":"a91077223f2775a5bed29753aadabf8b633fa37ac6732d4ea2d6292902bd9ea6","router":"eea003a89261fb854f659df507dda686cb4dd456b95c77b5de14aa8cc92d3181"}

def digest(x):return router.digest(x)
def sha(b):return hashlib.sha256(b).hexdigest()
def source():
    actual={"portfolio":portfolio.sha(portfolio.__file__),"router":portfolio.sha(router.__file__)}
    if actual!=PINS:raise ValueError("R9 source lineage requires exact pinned router and portfolio")
    return {"r9_commit":BASE_COMMIT,"source_pins":PINS,"lineage_source_sha256":portfolio.sha(__file__)}
def safe_file(path,cap):
    if path.is_symlink() or not path.is_file():raise ValueError("lineage file must be regular")
    with path.open("rb") as f:b=f.read(cap+1)
    if len(b)>cap:raise ValueError("lineage file byte bound")
    return b
def syncdir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
def write_exact(path,data):
    if path.is_symlink():raise ValueError("lineage symlink refused")
    with path.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
@contextmanager
def shared_parent_lock(path):
    # Existing R9 lock file only: never create or modify any parent file.
    fd=os.open(path/"portfolio.lock",os.O_RDONLY|os.O_NOFOLLOW)
    try:fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB);yield
    finally:os.close(fd)
@contextmanager
def fork_lock(destination,*,create=False):
    if destination.is_symlink():raise ValueError("lineage destination symlink")
    destination.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(destination.parent/(destination.name+".lineage.lock"),os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);yield
    finally:os.close(fd)

def snapshot(parent,request):
    state=portfolio.load_state(parent/"portfolio.json",request)
    if not state["entries"]:raise ValueError("cannot fork empty R9 state")
    files={"portfolio.json":safe_file(parent/"portfolio.json",portfolio.MAX_BYTES)}
    for item in request["operations"]:
        key=item["id"];entry=state["entries"].get(key);p=parent/(key+".child.json")
        if entry and entry["child_sha256"] is not None:
            b=safe_file(p,router.MAX_JSON)
            if sha(b)!=entry["child_sha256"]:raise ValueError("parent child hash disagreement")
            files[p.name]=b
        elif p.exists() or p.is_symlink():raise ValueError("unadmitted parent child")
    return state,files

def fork(request,parent,destination):
    """Copy exact R9 state under shared read-only parent lock.
    Destination is atomically installed and parent bytes are never rewritten.
    """
    source();portfolio.validate(request)
    parent=Path(parent);dst=Path(destination)
    if parent.is_symlink() or dst.is_symlink() or parent.resolve().is_relative_to(dst.resolve()) or dst.resolve().is_relative_to(parent.resolve()):raise ValueError("parent/destination must be disjoint")
    with fork_lock(dst,create=True):
        if dst.exists():raise ValueError("lineage destination already exists")
        with shared_parent_lock(parent):
            state,files=snapshot(parent,request)
            manifest={"schema":SCHEMA,"source":source(),"request_sha256":digest(request),"parent_files":{name:sha(b) for name,b in sorted(files.items())},"parent_attempts":{key:e["attempts"] for key,e in state["entries"].items()}}
            manifest["seal"]=digest(manifest)
            tmp=Path(tempfile.mkdtemp(prefix=".lineage-init-",dir=dst.parent))
            try:
                (tmp/"origin").mkdir();(tmp/"active").mkdir()
                for name,b in files.items():
                    write_exact(tmp/"origin"/name,b);write_exact(tmp/"active"/name,b)
                router.atomic_json(tmp/"manifest.json",manifest)
                syncdir(tmp/"origin");syncdir(tmp/"active");syncdir(tmp)
                os.rename(tmp,dst);syncdir(dst.parent)
            finally:
                if tmp.exists():shutil.rmtree(tmp)
    return manifest

def load(request,dst):
    source();portfolio.validate(request)
    if dst.is_symlink() or (dst/"origin").is_symlink() or (dst/"active").is_symlink():raise ValueError("lineage symlink")
    m=router.read_json(dst/"manifest.json",150_000)
    if type(m) is not dict or set(m)!={"schema","source","request_sha256","parent_files","parent_attempts","seal"} or m["schema"]!=SCHEMA or m["source"]!=source() or m["request_sha256"]!=digest(request) or m["seal"]!=digest({k:v for k,v in m.items() if k!="seal"}) or type(m["parent_files"]) is not dict or type(m["parent_attempts"]) is not dict:raise ValueError("stale or malformed lineage anchor")
    # Origin is immutable evidence, never dispatch into this directory. Names
    # are derived from fixed, validated operation IDs; no untrusted path joins.
    origin,ofiles=snapshot(dst/"origin",request)
    if {k:sha(b) for k,b in sorted(ofiles.items())}!=m["parent_files"] or {key:e["attempts"] for key,e in origin["entries"].items()}!=m["parent_attempts"]:raise ValueError("original snapshot changed")
    active,_=snapshot(dst/"active",request)
    for key,e in origin["entries"].items():
        now=active["entries"].get(key)
        if now is None or now["attempts"]<e["attempts"] or now["history"][:e["attempts"]]!=e["history"]:raise ValueError("historical attempt prefix changed")
    return m,origin,active

def advance(request,destination,*,rounds=3,max_jobs=4,native_dir=None,gtc_root=None,rustc=None):
    """Continue only child; independent real-router replays preserve lineage."""
    dst=Path(destination)
    with fork_lock(dst):
        m,origin,before=load(request,dst)
        if type(rounds) is not int or rounds<1 or rounds>portfolio.MAX_ROUNDS or any(rounds<=e["attempts"] for e in origin["entries"].values()):raise ValueError("new round must exceed every original inherited attempt within budget")
        run=portfolio.run(request,dst/"active",max_jobs=max_jobs,rounds=rounds,native_dir=native_dir,gtc_root=gtc_root,rustc=rustc)
        _,_,after=load(request,dst)
        # No successful-verification claim for a route last refused or a
        # merely inherited incumbent that was not actually replayed.
        tracks={}
        for item in request["operations"]:
            key=item["id"];old=origin["entries"].get(key);new=after["entries"].get(key)
            prefix=old["attempts"] if old else 0
            extra=[] if new is None else new["history"][prefix:]
            tracks[key]={"inherited_attempts":prefix,"new_attempts":len(extra),"independent_replayed":bool(extra) and extra[-1]["verified_this_attempt"] is True,
                         "new_verified_attempts":sum(x["verified_this_attempt"] is True for x in extra),
                         "last_decision":extra[-1]["decision"] if extra else None}
        complete=all(x["independent_replayed"] for x in tracks.values()) and all(after["entries"].get(i["id"],{}).get("attempts",0)>=rounds for i in request["operations"])
        return {"schema":RESULT,"source":source(),"input_sha256":digest(request),"origin_anchor":m["seal"],"verified":complete,
                "status":("verified_child_lineage" if run["metrics"]["attempted"] else "already_verified_lineage") if complete else "pending_or_refused","scope":"immutable R9 snapshot; exact child replay, fixed operation budgets; no global or cross-domain superiority",
                "fresh_verification_this_invocation":run["metrics"]["attempted"]>0 and run["metrics"]["refused"]==0,"tracks":tracks,"portfolio_run":run,"origin_files_preserved":True}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--input",type=Path,required=True);p.add_argument("--parent",type=Path);p.add_argument("--destination",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--rounds",type=int,default=3);p.add_argument("--max-jobs",type=int,default=4);p.add_argument("--native-dir",type=Path);p.add_argument("--gtc-root",type=Path);p.add_argument("--rustc",type=Path)
    a=p.parse_args()
    if a.output.resolve()==a.input.resolve() or a.output.resolve().is_relative_to(a.destination.resolve()) or (a.parent and a.output.resolve().is_relative_to(a.parent.resolve())) or (a.native_dir and a.output.resolve().is_relative_to(a.native_dir.resolve())):raise ValueError("protected output alias")
    q=router.read_json(a.input)
    if a.parent is not None:fork(q,a.parent,a.destination)
    out=advance(q,a.destination,rounds=a.rounds,max_jobs=a.max_jobs,native_dir=a.native_dir,gtc_root=a.gtc_root,rustc=a.rustc);router.atomic_json(a.output,out)
    return 0 if out["verified"] else 2
if __name__=="__main__":raise SystemExit(main())
