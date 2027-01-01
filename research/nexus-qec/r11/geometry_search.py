"""Operational 10T disjoint virtual assignments on canonical CSS subspaces.
SQLite commits each evaluated rank, with a content-identified immutable search contract.
"""
import argparse,hashlib,json,random,sqlite3,time
from pathlib import Path
from axiom_gtc import hardware_joint_search as g
from scientia_x import hardware_rank_space as space
from apedp_dyn.nexus_hardware_r11 import verify_intervals,verify_css_exact
from apedp_dyn import nexus_hardware_r11 as independent
from axiom_gtc import sparse_geometry_qec,hardware_css_geometry

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
M=0x9E3779B97F4A7C15
OFFSET=0xA5C3D7E19B
def rank_for(n,i):return space.permute(i,g.size(n),M,OFFSET+n)

def search(path,budget=32768,pilot=1024,anchor=None):
    if type(budget)is not int or budget>min(g.size(n) for n in g.SIZES) or budget<4*pilot:raise ValueError("budget")
    contract=dict(budget=budget,pilot=pilot,multiplier=M,offset=OFFSET,
                  sources={Path(m.__file__).name:hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest() for m in (g,space,independent,sparse_geometry_qec,hardware_css_geometry)},schema=2,driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    conn=sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode=WAL");conn.execute("PRAGMA synchronous=FULL")
    conn.executescript("CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL); CREATE TABLE IF NOT EXISTS jobs(rank INTEGER PRIMARY KEY,n INTEGER NOT NULL,idx INTEGER NOT NULL,result TEXT NOT NULL,sha TEXT NOT NULL,UNIQUE(n,idx));")
    ident=digest(contract)
    c=conn.execute("SELECT v FROM meta WHERE k='identity'").fetchone()
    if c and c[0]!=ident:raise ValueError("search identity changed")
    if not c:conn.execute("INSERT INTO meta VALUES('identity',?)",(ident,));conn.commit()
    def checkpoint():
        h=hashlib.sha256()
        for rank,n,i,v,sha in conn.execute("SELECT rank,n,idx,result,sha FROM jobs ORDER BY rank"):
            if digest(json.loads(v))!=sha or g.global_rank(n,rank_for(n,i))!=rank:raise ValueError("checkpoint record")
            h.update(f"{rank}:{sha}\n".encode())
        return h.hexdigest()
    if anchor is not None and checkpoint()!=anchor:raise ValueError("checkpoint anchor mismatch")
    start=time.process_time();reused=conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0];new=0
    def load(n,count):
        nonlocal new
        old={}
        for i,r,v,h in conn.execute("SELECT idx,rank,result,sha FROM jobs WHERE n=? AND idx<?",(n,count)):
            x=json.loads(v)
            if r!=g.global_rank(n,rank_for(n,i)) or digest(x)!=h:raise ValueError("checkpoint evidence mismatch")
            old[i]=x
        pending=[];out=[]
        for i in range(count):
            if i in old:x=old[i]
            else:
                r=rank_for(n,i);x=g.screen(n,r)
                pending.append((g.global_rank(n,r),n,i,json.dumps(x,sort_keys=True),digest(x)));new+=1
                if len(pending)>=512:
                    conn.executemany("INSERT INTO jobs VALUES(?,?,?,?,?)",pending);conn.commit();pending=[]
            if x is not None:out.append(x)
        if pending:conn.executemany("INSERT INTO jobs VALUES(?,?,?,?,?)",pending);conn.commit()
        return out
    pilots=[load(n,pilot) for n in g.SIZES]
    # Prefer successful *sparse* discoveries, not just rejection avoidance.
    yields=[sum(x["degree"]<=5 and x["edges"]<=4*n for x in a) for n,a in zip(g.SIZES,pilots)]
    budgets=space.adaptive_allocation(budget,pilot,yields)
    fixed=[budget//4+(i<budget%4) for i in range(4)]
    panels={}
    for mode,counts in (("fixed",fixed),("adaptive",budgets)):
        rows=[load(n,k) for n,k in zip(g.SIZES,counts)]
        front=[]
        for n,rs in zip(g.SIZES,rows):
            best_record={}
            for r in rs:
                key=r["edges"],r["degree"]
                if key not in best_record or r["rank"]<best_record[key]["rank"]:best_record[key]=r
            for key,r in sorted(best_record.items()):
                if not any(k!=key and k[0]<=key[0] and k[1]<=key[1] for k in best_record):
                    v=g.certify(r);verify_css_exact(v["n"],v["sx"],v["sz"],v["k"],v["dx"],v["dz"]);front.append(v)
        panels[mode]=dict(allocations=dict(zip(g.SIZES,counts)),valid_counts=dict(zip(g.SIZES,map(len,rows))),frontier=front)
    total=g.domain();agents=space.N_AGENTS;rng=random.Random(31011)
    examples=[]
    for a in sorted({0,agents-1,total%agents-1,total%agents,*[rng.randrange(agents) for _ in range(5000)]}):
        if not 0<=a<agents:continue
        lo,hi=space.interval(total,a)
        if space.owner(total,lo)!=a or space.owner(total,hi-1)!=a:raise ValueError("owner mismatch")
        if a<agents-1 and space.interval(total,a+1)[0]!=hi:raise ValueError("gap")
        examples.append((a,lo,hi))
    partition=verify_intervals(total,agents,examples)
    unique=conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    h=hashlib.sha256();owners=set()
    for rank,v in conn.execute("SELECT rank,sha FROM jobs ORDER BY rank"):
        h.update(f"{rank}:{v}\n".encode());owners.add(space.owner(total,rank))
        n,r=g.inverse_rank(rank)
        if g.global_rank(n,r)!=rank:raise ValueError("range roundtrip")
    # Whole-table identity is a deterministic checkpoint anchor, not a coverage claim.
    result=dict(scope="canonical labeled systematic CSS subspaces, exact finite partitions; no permutation-isomorphism or total-domain enumeration claim",
                contract=contract,partition=partition,boundary_checks=len(examples),pilot_valid_counts=list(map(len,pilots)),pilot_sparse_counts=yields,
                panels=panels,actual_unique_evaluations=unique,agents_with_evaluated_ranks=len(owners),prior_committed_evaluations=reused,new_evaluations=new,
                checkpoint_sha256=h.hexdigest(),cpu_seconds=time.process_time()-start)
    conn.close();return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--budget",type=int,default=32768);p.add_argument("--anchor");a=p.parse_args()
    x=search(a.db,a.budget,anchor=a.anchor);a.out.write_text(json.dumps(x,indent=2)+"\n")
    print({k:v for k,v in x.items() if k not in ("panels","contract")},flush=True)
    for k,v in x["panels"].items():
        print(k,v["allocations"],v["valid_counts"],[(r["n"],r["edges"],r["degree"],r["dx"],r["dz"]) for r in v["frontier"]],flush=True)
