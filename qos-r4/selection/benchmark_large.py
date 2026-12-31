"""Disclosed synthetic 100K-register inverse-heavy stress, frozen selector."""
from pathlib import Path
import tempfile,json,random,argparse
from benchmark_selection import execute,registry,digest
def main(out):
    model=json.loads((Path(__file__).parent/"model.json").read_bytes())
    rng=random.Random(926041);w=rng.sample(range(100000),9000);g=[]
    for i in range(0,len(w),9):
        a,b,c,d,e,f,h,j,k=w[i:i+9]
        g += [["CCX",a,b,c],["X",d],["CX",e,f],["CCX",b,a,c],["CX",e,f],["X",d],["X",h],["X",h],["CX",j,k],["CX",j,k]]
    case={"name":"disclosed-replicated-inverse-100k","family":"inverse-heavy-synthetic","circuit":{"version":"qos.circuit.v1","qubits":100000,"gates":g,"measure":[w[0],w[-1]]}}
    with tempfile.TemporaryDirectory()as d:
        a,_=execute(case,Path(d)/"fixed",registry(),"fixed",model);b,_=execute(case,Path(d)/"adaptive",registry(),"adaptive",model)
    assert a["best_metric"]==b["best_metric"]
    r={"passed":True,"scope":"disclosed favorable synthetic replicated inverse workload, no selector tuning or new training; actual R4 controller verified exact dirty-state equivalence; not full-width native quantum execution",
       "source_sha256":digest(case["circuit"]),"qubits":100000,"active_wires":len(w),"source_gates":len(g),"fixed":a,"adaptive":b}
    (out/"large-synthetic-selection.json").write_text(json.dumps(r,sort_keys=True,indent=2));print(a["attempts"],b["attempts"],a["wall_ns"],b["wall_ns"])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();main(a.out)
