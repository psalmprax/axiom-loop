"""Checkpointed optimization of explicitly disjoint offset arithmetic tiles.

This is a compact program representation, not a simulator of arbitrary
cross-tile entanglement. Callers must supply the original tile circuits.
Positions are constructed by cumulative widths, never trusted from input.
"""
from pathlib import Path
import argparse, gzip, hashlib, json, os, sys, tempfile
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"qos-r3/optimizer"))
MAX_WIDTH=10_000_000
MAX_TILES=100_000

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(x):
    return hashlib.sha256(canonical(x)).hexdigest()
def load(path):
    if path.suffix==".gz":
        with gzip.open(path,"rt",encoding="utf-8") as f:return json.load(f)
    return json.loads(path.read_text())
def metrics(c):
    return {"gates":len(c["gates"]),"toffoli_like":sum(g[0] in ("CCX","CCZ") for g in c["gates"])}
def write_atomic(path,data,*,immutable=False):
    raw=canonical(data)
    if path.exists():
        if path.read_bytes()==raw:return
        if immutable:raise ValueError("stored immutable tile is corrupt")
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".qos-")
    try:
        with os.fdopen(fd,"wb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
        if os.name!="nt":
            dfd=os.open(path.parent,os.O_RDONLY)
            try:os.fsync(dfd)
            finally:os.close(dfd)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def run(paths,pattern,repeats,db_path,output_dir,*,max_new_passes=1):
    from checkpoint_optimizer import run as improve
    if type(repeats) is not int or repeats<1 or type(max_new_passes) is not int or max_new_passes<0:raise ValueError("invalid budgets")
    if not pattern or any(type(i) is not int or not 0<=i<len(paths) for i in pattern):raise ValueError("bad template pattern")
    if len(pattern)*repeats>MAX_TILES:raise ValueError("explicit tile count exceeds cap")
    selected=sorted(set(pattern))
    sources={i:load(Path(paths[i])) for i in selected}
    for c in sources.values():
        if type(c.get("qubits")) is not int or c["qubits"]<1:raise ValueError("invalid width")
    block_width=sum(sources[i]["qubits"] for i in pattern)
    total=block_width*repeats
    if total>MAX_WIDTH:raise ValueError("program width exceeds 10M")
    layout={"version":"qos.disjoint-tiles.v1","scope":"tensor product of independent disjoint arithmetic blocks; no cross-tile gates","pattern":[digest(sources[i]) for i in pattern],"repeats":repeats,"qubits":total}
    results={};seen={}
    for i in selected:
        c=sources[i];h=digest(c)
        if h not in seen:seen[h]=improve(c,db_path,max_new_passes=max_new_passes)
        r=seen[h];best=r["circuit"];receipt=r["receipt"]
        if best["qubits"]!=c["qubits"] or best["measure"]!=c["measure"]:raise ValueError("tile interface changed")
        before,after=metrics(c),metrics(best)
        if any(after[k]>before[k] for k in before):raise ValueError("tile Pareto regression")
        ch=digest(best);write_atomic(Path(output_dir)/(ch+".json"),best,immutable=True)
        results[i]={"source_sha256":h,"best_sha256":ch,"qubits":c["qubits"],"before":before,"after":after,"checkpoint_receipt":receipt}
    offsets=[];p=0
    for _ in range(repeats):
        for i in pattern:
            r=results[i];offsets.append({"offset":p,"width":r["qubits"],"template_sha256":r["best_sha256"]});p+=r["qubits"]
    assert p==total
    summary={k:{m:repeats*sum(results[i][k][m] for i in pattern) for m in ("gates","toffoli_like")} for k in ("before","after")}
    result={"program_sha256":digest(layout),"layout":layout,"tiles":offsets,"templates":[results[i] for i in selected],"metrics":summary,"independently_optimized_templates":len(seen),"expanded_gate_list_created":False}
    write_atomic(Path(output_dir)/"program.json",result)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--template",action="append",type=Path,required=True);p.add_argument("--pattern",required=True);p.add_argument("--repeat",type=int,required=True);p.add_argument("--db",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--passes",type=int,default=1);a=p.parse_args()
    r=run(a.template,[int(x) for x in a.pattern.split(",")],a.repeat,a.db,a.output,max_new_passes=a.passes)
    print(json.dumps({k:r[k] for k in ("program_sha256","metrics","independently_optimized_templates","expanded_gate_list_created")},indent=2))
if __name__=="__main__":main()
