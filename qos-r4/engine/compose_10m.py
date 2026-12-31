"""Compose only the pinned disjoint R3 program from current R4 checkpoint anchors."""
from pathlib import Path
import argparse,json
import controller as c
from cli_r4 import registry

def compose(program,checkpoints,anchors):
    d=json.loads(Path(program).read_text());layout=d["layout"];tiles=d["tiles"]
    if d["program_sha256"]!=c.digest(layout) or layout["version"]!="qos.disjoint-tiles.v1" or layout["qubits"]!=10_000_000:raise c.Refusal("unsupported 10M program")
    if len(checkpoints)!=len(anchors):raise c.Refusal("each checkpoint requires external anchor")
    by_parent={};results=[]
    reg=registry()
    for path,anchor in zip(checkpoints,anchors):
        path=Path(path);s=c.read_json(path/"state.json")
        # Must validate the actual sealed artifacts and external anchor before
        # trusting the incumbent or any declared budgets.
        r=c.run(path,reg,max_passes=0,trusted_anchor=anchor)
        if r["state"]!="converged":raise c.Refusal("checkpoint has pending/blocked passes")
        par=s["parent_best_sha256"]
        if par in by_parent:raise c.Refusal("duplicate parent template")
        by_parent[par]=(r["best_sha256"],r["best_metric"],s["base_metric"])
        results.append(r)
    if set(by_parent)!=set(layout["pattern"]):raise c.Refusal("template identity set mismatch")
    pos=0;gates=0;ccx=0;old_gates=0;old_ccx=0;out=[]
    for i,t in enumerate(tiles):
        if t["offset"]!=pos or t["width"]!=100000 or t["template_sha256"]!=layout["pattern"][i%len(layout["pattern"])]:raise c.Refusal("invalid disjoint tile positions")
        h,m,old=by_parent[t["template_sha256"]];old_gates+=old["gates"];old_ccx+=old["toffoli_like"];out.append({**t,"template_sha256":h});gates+=m["gates"];ccx+=m["toffoli_like"];pos+=t["width"]
    if pos!=layout["qubits"] or len(tiles)!=layout["repeats"]*len(layout["pattern"]) or d["metrics"]["after"]!={"gates":old_gates,"toffoli_like":old_ccx}:raise c.Refusal("tile coverage mismatch")
    return {"passed":True,"qubits":pos,"tiles":len(out),"distinct_checkpoints":len(by_parent),"gates":gates,"toffoli_like":ccx,"old_metrics":d["metrics"]["after"],"candidate_hashes":sorted({t["template_sha256"]for t in out}),"new_optimization_attempts":sum(r["new_attempts"]for r in results),"all_artifact_parsing_skipped":all(r["artifact_parse_skipped"]for r in results),"source_program_sha256":d["program_sha256"],"layout_sha256":c.digest(out),"checkpoints":results,"scope":"disjoint offset composition only; independent literal native replay is separate evidence"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--program",required=True,type=Path);p.add_argument("--checkpoint",required=True,type=Path,action="append");p.add_argument("--anchor",required=True,action="append");p.add_argument("--out",type=Path);a=p.parse_args()
    x=compose(a.program,a.checkpoint,a.anchor)
    if a.out:a.out.write_text(json.dumps(x,indent=2))
    print(json.dumps(x,indent=2))
if __name__=="__main__":main()
