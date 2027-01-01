"""Scoped QEC candidate selection journal, frozen R2 + fresh exact proofs; no remote side effects."""
from __future__ import annotations
import argparse,fcntl,hashlib,importlib.util,json,os,re,sys,tempfile
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path

PINS={
"tiebound.py":"386165d5122c6dc633e867711fa7df9d40e614adbd99b8a296fa697cc8655642",
"tiebound_receipt.json":"e79019e181272a5d3bb8ae60253e9b94f13f9898aea5b5c559e627777683dc60",
"tie_replay.py":"915d4bf541797c4b2b4030f3c0c2c29703296f1e84248b9783dd13087cf30c4d",
"tie_replay_receipt.json":"a07bf792bd177130e180e956b4b276fcb0ed9b378101f62e48137b8d56302d0e",
"graph_bound.py":"5d2f6fc1cbe42988a37cb4d89a01b311027f69563f84ec3318e99d5675bef8c6",
"graph_tight.py":"7e16d92860dc59cae2f5e82e25cf7da8891c13bf484ef96151aeb67bf8eb6079",
"test_tiebound.py":"7becd8180224606e8d9366c30c563f7309e16dcaad9c92d3f946e3d9516aa84d",
"tests.log":"a0a028ca1e38c865d470fb3694f01defc007e4c0c3bc090bb7bd7940c6bf20fc"}
SCHEMA=1
FAMILY="stim_rotated_memory_xz_randomized_cardinality_first_v1"
NOISE={"data_x":"1/1000","data_z":"1/1000","readout":"1/1000","gate":"0","reset":"0","independent_faults":True}
TARGET="1/2000"
WIDTHS=(100000,10000000)
RUNTIME={"stim":"1.16.0","pymatching":"2.4.0","numpy":"2.3.5"}
HEX=re.compile(r"^[0-9a-f]{64}$")
def require(x,msg):
    if not x:raise ValueError(msg)
def canon(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def digest(x):
    return hashlib.sha256(canon(x)).hexdigest()
def file_sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rat(x):
    require(type(x) is str,"exact rational string required")
    q=Fraction(x);require(q>=0,"negative probability")
    return q
def ratstr(q): return str(q)
def contract(width,noise=None,target=TARGET):
    require(type(width) is int and width in WIDTHS,"unsupported logical width")
    require(canon(NOISE if noise is None else noise)==canon(NOISE),"unsupported noise contract; new proof required")
    require(rat(target)==Fraction(TARGET),"changed target requires separately authorized proof contract")
    return {"schema":SCHEMA,"logical_width":width,"noise":dict(NOISE),"joint_failure_budget":TARGET,
            "metric":"union_of_separate_X_Z_memory_bounds","rounds":"distance","decoder_family":FAMILY,"tie_range":64,"proof_K":31,"proof_runtime":RUNTIME}

def validate_sources(root):
    root=Path(root)
    for n,h in PINS.items():
        require(file_sha(root/n)==h,"frozen source pin mismatch: "+n)
    receipt=json.loads((root/"tiebound_receipt.json").read_text())
    require("independent graphlike memory model" in receipt["scope"] and "independent of errors" in receipt["scope"],"frozen scope mismatch")
    controls=json.loads((root/"tie_replay_receipt.json").read_text())
    require(len(controls["local"])==2 and all(r["checks"]==1712 and r["weight_mismatches"]==0 and r["weight0_or1_failures"]==0 and r["weight2_adverse_failures"]>0 for r in controls["local"]),"frozen local controls inadmissible")
    require({x["basis"] for x in controls["runs"]}=={"x","z"} and all(x["distance"]==13 and x["shots"]==100000 and x["logical_failures"]==0 and x["uncorrected_failures"]>0 for x in controls["runs"]),"frozen replay inadmissible")
    require("Ran 4 tests" in (root/"tests.log").read_text() and "\nOK" in (root/"tests.log").read_text(),"frozen tests inadmissible")
    return receipt,controls

def verify_proof(p,t=None):
    require(type(p) is dict and p["K"]==31 and p["secondary_random_range"]==64 and rat(p["tie_probability_upper"])==Fraction(65,128),"proof family mismatch")
    require(type(p["t"]) is int and 16<=p["t"]<=56 and (t is None or t==p["t"]),"proof tilt mismatch")
    require(p["fixedpoint_state_scale"]==10**16 and p["fixedpoint_weight_scale"]==10**4 and rat(p["r_upper"])<1,"proof arithmetic mismatch")
    require(HEX.fullmatch(p["exact_sha256"]) is not None,"proof exact bound fingerprint absent")
    q=rat(p["per_logical_upper"]); f=rat(p["finite_upper"]); tail=rat(p["tail_upper"])
    require(f<=q and tail<=q and q<=f+tail and f+tail-q<=Fraction(2,10**30),"outward proof sum mismatch")
    require(all(type(l) is int and rat(u)>=0 for l,u in p["term_uppers"]),"proof terms invalid")
    return q

def attempt(c,d,proofs,origin,t=None,source_hash=None):
    require(type(d) is int and d>=3 and d%2==1 and d<=31,"unsupported distance")
    require(set(proofs)=={"x","z"},"both basis proofs required")
    q=sum(verify_proof(p,t) for p in proofs.values())*c["logical_width"]
    require(all(p["term_uppers"][0][0]==d for p in proofs.values()),"distance mismatch")
    evidence={"x":proofs["x"]["exact_sha256"],"z":proofs["z"]["exact_sha256"]}
    arg={"contract_sha256":digest(c),"source_pins_sha256":digest(PINS),"distance":d,"origin":origin,"tilt":t}
    return {"id":digest(arg),"args":arg,"proof_hashes":evidence,"artifact_sha256":source_hash,
       "physical_per_logical":2*d*d-1,"modeled_physical_qubits":(2*d*d-1)*c["logical_width"],
       "joint_upper":ratstr(q),"passed":q<Fraction(c["joint_failure_budget"]),
       "native_replay_scope":"R2 actual d13 both bases only" if d==13 else "proof; R2 local decoder controls; no matched full-distance R2 shot claim"}

def baseline(c,receipt):
    rows={}
    for r in receipt["rows"]:
        d=r["distance"];b=r["basis"]
        require(d in (9,11,13,15) and b in ("x","z"),"unexpected frozen row")
        require(r["qubits"]==2*d*d-1 and r["best"] in r["trials"],"frozen row structure mismatch")
        require((d,b) not in rows,"duplicate frozen row")
        rows[d,b]=r
    out=[]
    for d in (9,11,13,15):
        p={b:rows[d,b]["best"] for b in ("x","z")}
        a=attempt(c,d,p,"frozen_r2",source_hash=PINS["tiebound_receipt.json"])
        declared=rows[d,"z"][f"joint_both_{c['logical_width']}_upper"]
        # Sum of individually outward-rounded probabilities may be higher
        # by at most 2 ulps times width; conservatively use our sum.
        q=rat(a["joint_upper"]);r=rat(declared);require(abs(q-r)<=Fraction(2*c["logical_width"],10**30),"frozen joint sum mismatch")
        require(a["passed"]==rows[d,"z"][f"joint_both_{c['logical_width']}_admitted"],"frozen declared admission mismatch")
        xt={z["t"]:z for z in rows[d,"x"]["trials"]}
        zt={z["t"]:z for z in rows[d,"z"]["trials"]}
        require(set(xt)==set(zt)=={24,28,32,40,48,56},"frozen tilt grid mismatch")
        for t in sorted(xt):
            out.append(attempt(c,d,{"x":xt[t],"z":zt[t]},"frozen_r2",t,PINS["tiebound_receipt.json"]))
        require(min(rat(x["joint_upper"]) for x in out if x["args"]["distance"]==d)==rat(a["joint_upper"]),"frozen best is inconsistent with trial ledger")
    return out

def best(attempts):
    passed=[a for a in attempts if a["passed"]]
    return min(passed,key=lambda a:(a["physical_per_logical"],rat(a["joint_upper"]),a["id"])) if passed else None

def atomic(path,x):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=path.name+".",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(canon(x)+b"\n");f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
        d=os.open(path.parent,os.O_DIRECTORY)
        try:os.fsync(d)
        finally:os.close(d)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

@contextmanager
def lock(path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("a+b") as f:
        fcntl.flock(f,fcntl.LOCK_EX);yield

class Selector:
    def __init__(self,path,source,c):
        self.path=Path(path);self.source=Path(source).resolve();self.contract=c
        self.artifacts=self.path.with_name(self.path.name+".proofs")
        self.lock=self.path.with_name(self.path.name+".lock")
    def fresh_id(self,d,t):
        return digest({"contract_sha256":digest(self.contract),"source_pins_sha256":digest(PINS),"distance":d,"origin":"fresh_exact","tilt":t})
    def artifact_path(self,id):return self.artifacts/(id+".json")
    def load_artifact(self,d,t,h=None):
        id=self.fresh_id(d,t);p=self.artifact_path(id)
        obj=json.loads(p.read_text());require(obj["id"]==id and obj["contract"]==self.contract and obj["pins"]==PINS and obj["distance"]==d and obj["tilt"]==t,"fresh artifact contract mismatch")
        actual=file_sha(p)
        if h is not None:require(actual==h,"fresh artifact fingerprint mismatch")
        return attempt(self.contract,d,obj["proofs"],"fresh_exact",t,actual)
    def recompute(self,d,t):
        # Load pinned code from its own directory, never an arbitrary new code path.
        # This is isolated library usage; all application inputs are exact typed values.
        require(type(d) is int and 3<=d<=31 and d%2==1 and type(t) is int and 16<=t<=56,"fresh attempt outside supported scope")
        import importlib.metadata
        for n,h in RUNTIME.items():require(importlib.metadata.version(n)==h,"proof runtime mismatch: "+n)
        for n in ("graph_bound","graph_tight","tiebound"):
            if n in sys.modules:
                require(Path(sys.modules[n].__file__).resolve()==self.source/(n+".py"),"foreign proof module already loaded")
        sys.path.insert(0,str(self.source))
        try:
            from graph_bound import make_circuit,graph_from_dem
            from tiebound import count_bound
            proofs={}
            for b in ("x","z"):
                c=make_circuit(b,d);_,edges,_=graph_from_dem(c)
                row,q=count_bound(c,d,edges,t)
                require(rat(row["per_logical_upper"])>=q,"fresh probability rounding violated")
                proofs[b]=row
        finally:sys.path.pop(0)
        id=self.fresh_id(d,t)
        return {"id":id,"contract":self.contract,"pins":PINS,"distance":d,"tilt":t,"proofs":proofs}
    def _state(self,frozen):
        if not self.path.exists():
            return {"schema":SCHEMA,"contract":self.contract,"pins":PINS,"attempts":list(frozen),"incumbent":best(frozen),"seeded_frozen_count":len(frozen)}
        envelope=json.loads(self.path.read_text());s=envelope["state"]
        require(digest(s)==envelope["state_sha256"],"checkpoint commitment mismatch")
        require(s["schema"]==SCHEMA and s["contract"]==self.contract and s["pins"]==PINS,"checkpoint scope/pins mismatch")
        require(s["attempts"][:len(frozen)]==frozen and s["seeded_frozen_count"]==len(frozen),"frozen attempts changed")
        ids=set()
        for a in s["attempts"]:
            require(a["id"] not in ids,"duplicate checkpoint attempt");ids.add(a["id"])
        for a in s["attempts"][len(frozen):]:
            require(a["args"]["origin"]=="fresh_exact","invalid fresh origin")
            require(a==self.load_artifact(a["args"]["distance"],a["args"]["tilt"],a["artifact_sha256"]),"fresh attempt differs from proof")
        require(s["incumbent"]==best(s["attempts"]),"incumbent does not match verified ledger")
        return s
    def _save(self,s):
        atomic(self.path,{"state":s,"state_sha256":digest(s)})
    def run(self,plan=(),max_new=None):
        require(max_new is None or type(max_new) is int and max_new>=0,"invalid max_new")
        with lock(self.lock):
            receipt,_=validate_sources(self.source)
            frozen=baseline(self.contract,receipt);s=self._state(frozen)
            initial=not self.path.exists(); self._save(s)
            new=0; cached=0; existing={(a["args"]["distance"],a["args"]["tilt"]) for a in s["attempts"]}
            for d,t in plan:
                require(type(d) is int and 3<=d<=31 and d%2==1 and type(t) is int and 16<=t<=56,"candidate out of scope")
                id=self.fresh_id(d,t)
                if (d,t) in existing:cached+=1;continue
                if max_new is not None and new>=max_new:break
                p=self.artifact_path(id)
                if p.exists():
                    # Crash after proof artifact but before journal commit is recoverable,
                    # but only after explicit verification by recomputing the uncommitted proof.
                    obj=self.recompute(d,t)
                    require(json.loads(p.read_text())==obj,"orphan artifact changed")
                else:
                    obj=self.recompute(d,t);atomic(p,obj)
                a=self.load_artifact(d,t)
                s["attempts"].append(a);s["incumbent"]=best(s["attempts"]);existing.add((d,t))
                self._save(s);new+=1
            return {"created":initial,"frozen_attempts_reused":len(frozen),"fresh_proofs_executed":new,
                    "already_committed_attempts_skipped":cached,"state_sha256":digest(s),"incumbent":s["incumbent"],
                    "attempt_count":len(s["attempts"])}
    def audit_fresh(self):
        with lock(self.lock):
            receipt,_=validate_sources(self.source);s=self._state(baseline(self.contract,receipt))
            for a in s["attempts"]:
                if a["args"]["origin"]=="fresh_exact":
                    d=a["args"]["distance"];t=a["args"]["tilt"]
                    require(self.recompute(d,t)==json.loads(self.artifact_path(a["id"]).read_text()),"fresh proof independent replay mismatch")
            return True

def main():
    a=argparse.ArgumentParser();a.add_argument("--checkpoint",type=Path,required=True);a.add_argument("--evidence-dir",type=Path,required=True);a.add_argument("--width",type=int,required=True)
    a.add_argument("--target",default=TARGET);a.add_argument("--noise-json");a.add_argument("--candidate",action="append",default=[],help="distance:tilt")
    a.add_argument("--max-new",type=int);a.add_argument("--audit-fresh",action="store_true");args=a.parse_args()
    c=contract(args.width,json.loads(args.noise_json) if args.noise_json else None,args.target)
    sel=Selector(args.checkpoint,args.evidence_dir,c)
    plan=[tuple(map(int,x.split(":"))) for x in args.candidate]
    if args.audit_fresh:print(json.dumps({"audit_fresh":sel.audit_fresh()}))
    else:print(json.dumps(sel.run(plan,args.max_new),indent=2))
if __name__=="__main__":main()
