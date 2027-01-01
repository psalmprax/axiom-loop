"""Bounded host research optimizer for NEXUS-QOS, not a guest scheduler.

Fixed trusted adapters execute real source-built Rust and independent oracles.
Each round compares candidates on the same fresh, deterministic input panel.
Atomic per-job SQLite checkpoints retain selected or rejected candidates.
No generic command strings, no external worker/service, no stage/production promotion.
"""
from pathlib import Path
import argparse, contextlib, fcntl, hashlib, json, os, random, sqlite3, struct
import subprocess, sys, time, shutil

TRACKS=("compiler","qec","filesystem","network")
# Only compiler/QEC have a deterministic matched operation metric for promotion.
# The other tracks run validation, explicitly retaining the incumbent.
ROUNDS={"compiler":2,"qec":2,"filesystem":1,"network":1}
SEEDS={"compiler":(27010111,27010112),"qec":(27010121,27010122),
       "filesystem":(27010131,),"network":(27010141,)}
INITIAL={"compiler":"python-adjacent","qec":"rust-dense",
         "filesystem":"rust-banked-existing","network":"rust-local"}

def canonical(obj):return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(obj):return hashlib.sha256(canonical(obj)).hexdigest()
def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1<<20),b""):h.update(chunk)
    return h.hexdigest()
def source_tree(root,paths):
    found={}
    for rel in paths:
        path=root/rel
        if not path.is_file() or path.is_symlink():raise ValueError("missing or symlinked pinned source: "+str(path))
        found[str(rel)]=sha(path)
    return found
def py_paths(root,rel):
    return [str(p.relative_to(root)) for p in sorted((root/rel).glob("*.py"))]
COMMANDS=[]
def cmd(args,cwd,timeout=180,data=None):
    t=time.perf_counter_ns()
    p=subprocess.run([str(x) for x in args],cwd=cwd,check=True,capture_output=True,timeout=timeout,input=data,
        env={**os.environ,"OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1","PYTHONDONTWRITEBYTECODE":"1"})
    COMMANDS.append(dict(argv=[str(x) for x in args],cwd=str(cwd),input_sha256=None if data is None else hashlib.sha256(data).hexdigest(),stdout_sha256=hashlib.sha256(p.stdout).hexdigest(),exit_code=p.returncode,elapsed_ns=time.perf_counter_ns()-t))
    return p.stdout
def atomic(path,data):
    tmp=path.with_suffix(".tmp")
    with tmp.open("wb") as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)
    fd=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)

class Fleet:
    def __init__(self,a):
        self.a=a;self.work=a.work.resolve();self.work.mkdir(parents=True,exist_ok=True)
        self.lock=(self.work/"writer.lock").open("a+b")
        fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.db=sqlite3.connect(self.work/"checkpoint.sqlite",isolation_level=None)
        self.db.row_factory=sqlite3.Row
        self.db.executescript("""PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;
          CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS jobs(track TEXT,round INTEGER,job_id TEXT NOT NULL UNIQUE,
          parent TEXT NOT NULL,candidate TEXT NOT NULL,input_id TEXT NOT NULL,seed INTEGER NOT NULL,
          result TEXT NOT NULL,result_sha TEXT NOT NULL,artifact TEXT NOT NULL,
          PRIMARY KEY(track,round));""")
        v=a.v02;self.files=[
            "rust/compiler.rs","rust/compiler_harness.rs","tools/compiler_driver.c","tools/sparse_reference.py",
            "rust/qec.rs","tools/qec_reference.py","rust/filesystem.rs","rust/filesystem.h",
            "tests/filesystem_host.c","tools/filesystem_reference.py","rust/nexus_distributed.rs",
            "rust/stream.rs","tools/test_nexus_distributed.py","tools/nexus_distributed_client.py",
            "tools/test_nexus_ghz_network.py"]
        self.manifest=self.identity()
        self.id=digest(self.manifest)
        old=self.db.execute("SELECT value FROM meta WHERE key='identity'").fetchone()
        if old is None:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.executemany("INSERT INTO meta VALUES(?,?)",[("identity",self.id),("manifest",canonical(self.manifest).decode())])
            self.db.execute("COMMIT")
        elif old[0]!=self.id:raise ValueError("source/tool/input identity changed; use a separate checkpoint")
        if self.db.execute("SELECT value FROM meta WHERE key='manifest'").fetchone()[0]!=canonical(self.manifest).decode():
            raise ValueError("manifest mismatch")
        self.validate()
        atomic(self.work/"manifest.json",canonical(self.manifest))
    def identity(self):
        a=self.a
        return dict(version=1,engine=sha(__file__),v02=source_tree(a.v02,self.files),
            loop=source_tree(a.loop,py_paths(a.loop,"axiom_loop/nexusq")+py_paths(a.loop,"axiom_loop/vqc")),
            gtc=source_tree(a.gtc,py_paths(a.gtc,"src/axiom_gtc")),
            rustc=sha(a.rustc),rust_version=cmd([a.rustc,"--version"],a.v02).decode().strip(),
            gcc=sha(a.gcc),python=sha(sys.executable),python_version=sys.version,
            track_rounds=ROUNDS,seeds=SEEDS)
    def validate(self):
        if any(r[0] not in TRACKS for r in self.db.execute("SELECT DISTINCT track FROM jobs")):raise ValueError("unknown checkpoint track")
        for track in TRACKS:
            inc=self.initial_id(track);policy=INITIAL[track]
            for expected_round,row in enumerate(self.db.execute("SELECT * FROM jobs WHERE track=? ORDER BY round",(track,))):
                r=json.loads(row["result"]);p=(self.work/row["artifact"]).resolve()
                if not p.is_relative_to(self.work)or not p.is_file():raise ValueError("missing/outside artifact")
                if sha(p)!=row["result_sha"]or canonical(r)!=p.read_bytes():raise ValueError("checkpoint receipt tampered")
                rnd=row["round"]
                if rnd!=expected_round or rnd>=ROUNDS[track]:raise ValueError("noncontiguous checkpoint round")
                seed=SEEDS[track][rnd]
                candidate=self.policy(track,rnd,policy)
                expected=self.job_identity(track,rnd,seed,inc,candidate)
                if (row["job_id"],row["parent"],row["candidate"],row["input_id"],row["seed"])!=expected:
                    raise ValueError("checkpoint lineage mismatch")
                if (r["track"]!=track or r["round"]!=rnd or r["incumbent_policy"]!=policy or r["candidate_policy"]!=candidate
                    or r["job_id"]!=expected[0] or r["parent_candidate_id"]!=inc or r["input_id"]!=expected[3] or r["seed"]!=seed
                    or digest(r["input_panel"])!=r["input_panel_sha256"]):
                    raise ValueError("checkpoint semantic mismatch")
                win=self.gate(r)
                if r["decision"]!=("promote" if win else "retain"):raise ValueError("checkpoint promotion mismatch")
                # Revalidate every recorded artifact byte, not the old comparison.
                for name,h in r["artifacts"].items():
                    f=(p.parent/name).resolve()
                    if not f.is_relative_to(p.parent)or not f.is_file()or sha(f)!=h:raise ValueError("artifact hash mismatch")
                if win:inc=row["job_id"];policy=candidate
    def initial_id(self,track):return digest([self.id,track,INITIAL[track]])
    def policy(self,track,rnd,inc):
        if track=="compiler":return "rust-extended" if rnd==0 else "rust-second-fixedpoint"
        if track=="qec":return "rust-adaptive" if rnd==0 else "rust-adaptive-sorted-locations"
        if track=="filesystem":return "rust-fs-noop-audit"
        return "rust-network"
    def job_identity(self,t,r,s,parent,c):
        inp=digest([self.id,t,r,s,"fixed-random-panel-or-validation"])
        jid=digest([self.id,t,r,s,parent,c,inp])
        return jid,parent,c,inp,s
    @staticmethod
    def gate(r):
        if not r["correctness"] or not r["comparable"]:return False
        costs=r["cost_vectors"]
        if not costs:return False
        return (all(len(a)==len(b) and all(type(x) is int and type(y) is int and 0<=x<=y for x,y in zip(a,b)) for a,b in costs)
                and any(any(x<y for x,y in zip(a,b)) for a,b in costs))
    def run(self,limit):
        fresh=0;reused=0;records=[];a=self.a
        for track in TRACKS:
            inc=self.initial_id(track);policy=INITIAL[track]
            for rnd in range(ROUNDS[track]):
                seed=SEEDS[track][rnd];candidate=self.policy(track,rnd,policy)
                jid,parent,cand,inp,seed=self.job_identity(track,rnd,seed,inc,candidate)
                row=self.db.execute("SELECT * FROM jobs WHERE job_id=?",(jid,)).fetchone()
                if row is not None:
                    r=json.loads(row["result"]);reused+=1
                elif fresh>=limit:break
                else:
                    # Each job owns a disjoint immutable output namespace.
                    # Failed/incomplete job never counts as completed; retry in new attempt.
                    base=self.work/"attempts"/track/jid;base.mkdir(parents=True,exist_ok=True)
                    attempt=base/("attempt-%d"%time.time_ns());attempt.mkdir()
                    before=self.identity()
                    if digest(before)!=self.id:raise ValueError("pinned source changed before execution")
                    COMMANDS.clear()
                    r=getattr(self,"run_"+track)(attempt,seed,policy,candidate)
                    atomic(attempt/"commands.json",canonical(COMMANDS))
                    r["input_panel_sha256"]=digest(r["input_panel"])
                    if digest(self.identity())!=self.id:raise ValueError("pinned source changed during execution")
                    r.update(track=track,round=rnd,seed=seed,incumbent_policy=policy,candidate_policy=candidate,
                             parent_candidate_id=parent,input_id=inp,job_id=jid)
                    r["decision"]="promote" if self.gate(r) else "retain"
                    r["artifacts"]={str(p.relative_to(attempt)):sha(p) for p in sorted(attempt.rglob("*")) if p.is_file() and p.name!="receipt.json"}
                    data=canonical(r);out=attempt/"receipt.json";atomic(out,data)
                    self.db.execute("BEGIN IMMEDIATE")
                    self.db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?)",(track,rnd,jid,parent,cand,inp,seed,data.decode(),sha(out),str(out.relative_to(self.work))))
                    self.db.execute("COMMIT");fresh+=1
                records.append({k:r[k] for k in ("track","round","decision","candidate_policy","job_id","summary")})
                if r["decision"]=="promote":inc=jid;policy=cand
        self.validate()
        report=dict(identity=self.id,fresh_jobs=fresh,reused_jobs=reused,completed=len(records),total=sum(ROUNDS.values()),records=records,
                    scope="host research validation; all selections local to matched panel; no OS default changed",
                    anchor=digest([dict(r) for r in self.db.execute("SELECT * FROM jobs ORDER BY track,round")]))
        atomic(self.work/"fleet-receipt.json",canonical(report));return report
    def setup_imports(self):
        a=self.a
        for p in (a.loop,a.gtc/"src",a.v02/"tools"):
            if str(p) not in sys.path:sys.path.insert(0,str(p))
    def run_compiler(self,d,seed,inc,cand):
        self.setup_imports();a=self.a
        from axiom_loop.nexusq.language import compile_source,ARITY
        from axiom_loop.nexusq.optimizer import optimize
        from sparse_reference import OPS,ZERO,ONE,column,add,mul
        rust=a.rustc
        archive=d/"compiler.a";driver=d/"compiler-driver"
        cmd([rust,"--edition=2021","--target","x86_64-unknown-none","--crate-type","staticlib","-C","opt-level=s","-C","panic=abort","-C","code-model=large","-C","relocation-model=static","-C","no-redzone=yes","-C","overflow-checks=yes",a.v02/"rust/compiler_harness.rs","-o",archive],d)
        cmd([a.gcc,"-O2","-no-pie",a.v02/"tools/compiler_driver.c",archive,"-o",driver],d)
        def source(w,gs):
            body="".join(op+"("+",".join(f"q[{i}]" for i in qs)+");" for op,*qs in gs)
            return f"quantum fn f()->bits[{w}]{{q=qubits[{w}]();"+body+"return measure(q);}"
        def rust_opt(w,gs):
            raw=cmd([driver,"1"],d,5,source(w,gs).encode())
            if len(raw)!=284:raise ValueError("compiler ABI response")
            status,width,n,old,edits,copies=struct.unpack_from("<iIIIIQ",raw)
            if status or width!=w or old!=len(gs) or copies or n>64:raise ValueError("compiler response")
            return tuple((OPS[o-1],*[x,y,z][:ARITY[OPS[o-1]]]) for o,x,y,z in
                 [struct.unpack_from("4B",raw,28+4*i) for i in range(n)])
        def unitary(w,gs):
            dim=1<<w;cols=[]
            for initial in range(dim):
                state=[ZERO]*dim;state[initial]=ONE
                for op,*qs in gs:
                    masks=[1<<q for q in qs];outside=~sum(masks);out=[ZERO]*dim
                    for word,amp in enumerate(state):
                        if amp==ZERO:continue
                        loc=sum(int(bool(word&m))<<i for i,m in enumerate(masks))
                        for k,c in column(op,loc):
                            dst=(word&outside)|sum(m for i,m in enumerate(masks) if k>>i&1)
                            out[dst]=add(out[dst],mul(c,amp))
                    state=out
                cols.append(state)
            return cols
        def cst(gs):
            return [len(gs),sum(op in ("CCX","CCZ") for op,*_ in gs),sum(op in ("H","T","TDG") for op,*_ in gs)]
        rng=random.Random(seed);rows=[];vectors=[];entries=0
        for j in range(24):
            w=rng.randrange(2,5);gs=[]
            for _ in range(rng.randrange(7,22)):
                op=rng.choice([o for o in OPS if ARITY[o]<=w]);gs.append((op,*rng.sample(range(w),ARITY[op])))
            program=compile_source(source(w,gs))
            py=optimize(program)[0].gates;first=rust_opt(w,gs)
            base=py if inc=="python-adjacent" else first
            candidate=first if cand=="rust-extended" else rust_opt(w,first)
            u=unitary(w,gs)
            if unitary(w,base)!=u or unitary(w,candidate)!=u:raise ValueError("full signed unitary mismatch")
            entries+=(1<<w)**2;vectors.append([cst(candidate),cst(base)])
            rows.append(dict(width=w,source=gs,baseline=base,candidate=candidate,cost=vectors[-1]))
        atomic(d/"panel.json",canonical(rows))
        return dict(correctness=True,comparable=True,cost_vectors=vectors,input_panel=[{"width":r["width"],"source":r["source"]} for r in rows],summary={"cases":len(rows),"exact_matrix_entries":entries,
                    "baseline_gates":sum(b[0] for _,b in vectors),"candidate_gates":sum(c[0] for c,_ in vectors),
                    "strict_rows":sum(c!=b for c,b in vectors),"scope":"full-unitary exact, no timing claim"})
    def run_qec(self,d,seed,inc,cand):
        self.setup_imports();a=self.a
        import qec_reference as q
        lib=d/"libqec.so";cmd([a.rustc,"--edition=2021","--crate-type","cdylib","-O","-C","overflow-checks=yes",a.v02/"rust/qec.rs","-o",lib],d)
        l=q.load(lib);rng=random.Random(seed);vectors=[];rows=[];states=0
        def evaluate(dn,k,loc,policy):
            data=loc
            if policy=="rust-adaptive-sorted-locations":
                data=sorted(loc,key=lambda x:(len({m for m,w in x[1] if w}),x[0],x[1]))
            stat,r=q.decode(l,dn,k,data,policy!="rust-dense")
            if stat:raise ValueError("QEC decoder refusal on bounded panel")
            return r
        for i in range(32):
            dn=rng.randrange(0,8);k=rng.randrange(1,4);S=1<<(dn+k);loc=[]
            for _ in range(rng.randrange(2,9)):
                den=rng.randrange(2,17);remaining=den;alts=[]
                for _ in range(rng.randrange(1,7)):
                    w=rng.randrange(remaining+1);remaining-=w;alts.append((rng.randrange(S),w))
                loc.append((den,alts))
            ref=q.fourier_reference(dn,k,loc);b=evaluate(dn,k,loc,inc);c=evaluate(dn,k,loc,cand)
            for x in (b,c):
                if (x["mass"],x["decision"],x["den"],x["failure"])!=ref:raise ValueError("exact posterior mismatch")
            vectors.append([[c["state_visits"],c["transitions"],2*S*16],[b["state_visits"],b["transitions"],2*S*16]])
            rows.append(dict(d=dn,k=k,locations=loc,reference_sha=digest(ref),cost=vectors[-1]));states+=S
        atomic(d/"panel.json",canonical(rows))
        return dict(correctness=True,comparable=True,cost_vectors=vectors,input_panel=[{k:r[k] for k in ("d","k","locations")} for r in rows],summary={"cases":len(rows),"joint_states":states,
            "baseline_visits":sum(b[0] for _,b in vectors),"candidate_visits":sum(c[0] for c,_ in vectors),
            "baseline_transitions":sum(b[1] for _,b in vectors),"candidate_transitions":sum(c[1] for c,_ in vectors),
            "strict_rows":sum(c!=b for c,b in vectors),"scope":"bounded exact independent categorical terminal parity"})
    def run_filesystem(self,d,seed,inc,cand):
        a=self.a;archive=d/"filesystem.a";host=d/"filesystem-host"
        cmd([a.rustc,"--edition=2021","--crate-type","staticlib","-C","opt-level=3","-C","overflow-checks=yes",a.v02/"rust/filesystem.rs","-o",archive],d)
        cmd([a.gcc,"-O2","-Wno-misleading-indentation",a.v02/"tests/filesystem_host.c",archive,"-lpthread","-ldl","-lm","-o",host],d)
        out=d/"reference.json";cmd([sys.executable,a.v02/"tools/filesystem_reference.py",host,"--output",out],d,300)
        r=json.loads(out.read_text());n=r["noop_optimization"]
        if not n["byte_exact_unchanged"]or n["actual_written_sectors"]!=0 or not r["transaction_recovery"]["all_recovered_old_or_new"]:
            raise ValueError("filesystem oracle mismatch")
        return dict(correctness=True,comparable=False,cost_vectors=[],input_panel={"suite_source":sha(a.v02/"tools/filesystem_reference.py"),"actual_seed_fixed_by_suite":True},summary={"native_invocations":r["native_process_invocations"],
            "no_op_repeats":n["repeats"],"no_op_written_sectors":n["actual_written_sectors"],
            "scope":"fresh host file-backed crash/fault audit; no matched previous implementation, retain incumbent"})
    def run_network(self,d,seed,inc,cand):
        a=self.a;binary=d/"distributed";old=d/"incumbent"
        cmd([a.rustc,"--edition","2021","-O","-D","warnings",a.v02/"rust/nexus_distributed.rs","-o",binary],d)
        cmd([a.rustc,"--edition","2021","-O","-D","warnings",a.v02/"rust/stream.rs","-o",old],d)
        # Actual matched GHZ stream, same range, hash, and independent incumbent;
        # use fresh seed-derived n, never promote on singleton wall timing.
        n=250000+seed%1000
        def arm(mode,checkpoint):
            return json.loads(cmd([binary,mode,"--n",n,"--workers",4,"--shards",4,"--checkpoint",checkpoint,"--fault-first","none"],d,90))
        x=arm("ghz",d/"network-checkpoint");y=arm("ghz-local",d/"local-checkpoint")
        z=json.loads(cmd([old,"coordinate",n,4],d,90))
        keys=("zero","one","serial_fnv64","logical_slots")
        if any(x[k]!=y[k]or x[k]!=z[k] for k in keys):raise ValueError("network incumbent mismatch")
        v=arm("ghz",d/"network-checkpoint")
        if v["fresh"]!=0 or v["reused"]!=4 or any(v[k]!=x[k] for k in keys):raise ValueError("network restart mismatch")
        atomic(d/"network.json",canonical({"network":x,"local":y,"incumbent":z,"resume":v}))
        return dict(correctness=True,comparable=False,cost_vectors=[],input_panel={"copies":n,"width":40,"workers":4,"shards":4},summary={"copies":n,"logical_slots":x["logical_slots"],
            "matching_hash":x["serial_fnv64"],"fresh_shards":x["fresh"],"resumed_shards":v["reused"],
            "scope":"matched local/loopback/stream; no deterministic end-to-end speed gate, retain local"})
    def close(self):self.db.close();self.lock.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("work","v02","loop","gtc","rustc"):
        p.add_argument("--"+name,required=True,type=Path)
    p.add_argument("--gcc",type=Path,default=Path(shutil.which("gcc") or "gcc"))
    p.add_argument("--max-jobs",type=int,default=6)
    p.add_argument("--anchor")
    a=p.parse_args()
    for name in ("work","v02","loop","gtc","rustc","gcc"):setattr(a,name,getattr(a,name).resolve())
    if not 0<=a.max_jobs<=6:p.error("max-jobs range")
    f=Fleet(a)
    try:
        if a.anchor:
            # SQLite logical state pin independent of WAL representation.
            before=digest([dict(r) for r in f.db.execute("SELECT * FROM jobs ORDER BY track,round")])
            if before!=a.anchor:raise ValueError("checkpoint anchor mismatch")
        report=f.run(a.max_jobs)
        report["anchor"]=digest([dict(r) for r in f.db.execute("SELECT * FROM jobs ORDER BY track,round")])
        print(json.dumps(report,indent=2))
    finally:f.close()
if __name__=="__main__":main()
