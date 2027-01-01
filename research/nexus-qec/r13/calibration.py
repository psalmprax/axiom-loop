"""Strict, provenance-preserving historical calibration ingestion and scoped replay."""
import json,lzma,hashlib,math
from pathlib import Path
from contextlib import contextmanager
import numpy as np
from joint_search import *
import snapshot,topology

def load_profile(path):
    raw=lzma.decompress(Path(path).read_bytes()) if str(path).endswith(".xz") else Path(path).read_bytes()
    d=json.loads(raw)
    if not isinstance(d.get("source"),str) or not isinstance(d.get("calibration_date"),str) or len(d.get("blob_sha",""))!=40:raise ValueError("calibration provenance")
    if len(d["qubits"])!=127 or [q["i"] for q in d["qubits"]]!=list(range(127)):raise ValueError("qubit census")
    fields=("T1","T2","readout_error","prob_meas0_prep1","prob_meas1_prep0","readout_length")
    for q in d["qubits"]:
        if any(type(q.get(k)) not in (int,float) or not math.isfinite(q[k]) for k in fields):raise ValueError("qubit values")
        if min(q["T1"],q["T2"],q["readout_length"])<=0 or any(not 0<=q[k]<=1 for k in fields[2:5]):raise ValueError("qubit domain")
    keys=set()
    for g in d["gates"]:
        name=g["gate"];ids=tuple(g["q"]);key=name,ids
        if key in keys or name not in ("id","sx","rz","x","reset","ecr") or len(ids)!=(2 if name=="ecr" else 1) or len(set(ids))!=len(ids) or any(type(i)is not int or not 0<=i<127 for i in ids):raise ValueError("gate identity")
        keys.add(key)
        t=g.get("gate_length");p=g.get("gate_error",0.)
        if type(t) not in (int,float) or not math.isfinite(t) or t<0 or type(p) not in (int,float) or not math.isfinite(p) or not 0<=p<=1:raise ValueError("gate values")
    if not all((g,(i,)) in keys for i in range(127) for g in ("id","sx","rz","x","reset")):raise ValueError("single-qubit census")
    return d

@contextmanager
def device(d):
    # All prior import users retain the same dict identities; clear caches.
    old=(snapshot.DATA.copy(),snapshot.QUBITS.copy(),snapshot.GATES.copy(),snapshot.EXCLUDED_QUBITS.copy())
    try:
        snapshot.DATA.clear();snapshot.DATA.update(d)
        snapshot.QUBITS.clear();snapshot.QUBITS.update((q["i"],q) for q in d["qubits"])
        snapshot.GATES.clear();snapshot.GATES.update(((g["gate"],tuple(g["q"])),g) for g in d["gates"])
        snapshot.EXCLUDED_QUBITS.clear();snapshot.EXCLUDED_QUBITS.update(q["i"] for q in d["qubits"] if not(0<=q["prob_meas0_prep1"]<.5 and 0<=q["prob_meas1_prep0"]<.5))
        topology.network.cache_clear()
        yield
    finally:
        for obj,orig in zip((snapshot.DATA,snapshot.QUBITS,snapshot.GATES,snapshot.EXCLUDED_QUBITS),old):obj.clear();obj.update(orig)
        topology.network.cache_clear()

def test_transfer(lib,out):
    fn=load_annealer(lib);rows=[]
    for path in sorted((HERE/"profiles").glob("*.xz")):
        d=load_profile(path)
        with device(d):
            net=route_network(1,0,50000)
            # Equal search expenditure: count-only vs actual calibration unary
            # + pair cost; seeds/selection use only calibration and train data.
            for obj in ("count","joint"):
                panel=[]
                for i in range(6):
                    p,v=placement(fn,native("x",3),net,100000,143000+i,obj)
                    qcs={};scores=[]
                    for b in "xz":
                        src=native(b,3);qc=lower(src,p,net,i%2)
                        qcs[b]=(src,qc)
                        scores.append(screen(qc,src,4096,144000+(b=="z")*101))
                    panel.append((sum(sum(s["failures"]) for s in scores),p,qcs,scores))
                _,mapping,qcs,scores=min(panel,key=lambda v:v[0])
                for b in "xz":
                    src,qc=qcs[b];c=convert(qc,src)
                    locs,_,n,o=signatures(c);mat,dec,dist=posterior(locs,n,o);del mat
                    r=[]
                    for j,label in enumerate(LABELS):
                        ds,y=model(c,qc,label).compile_detector_sampler(seed=145000+j*173+(b=="z")*101).sample(32768,separate_observables=True)
                        f=int(np.count_nonzero(dec[np.asarray(masks(ds),dtype=np.int64)]!=y[:,0]))
                        r.append(dict(profile=label,shots=32768,failures=f))
                    val=audit_counts(src,AerSimulator(method="stabilizer",max_parallel_threads=1).run(qc,shots=128,seed_simulator=134999).result().get_counts());require(val["raw_syndrome_shots"]==val["raw_observable_flips"]==0,"ideal replay")
                    files=save(path.name.split(".")[0]+"-"+obj+"-"+b,src,qc)
                    row=dict(backend=d["backend"],snapshot_date=d["calibration_date"],calibration_source=d["source"],source_blob=d["blob_sha"],method=obj,basis=b,mapping=mapping,resources=resources(qc),training=scores,rows=r,ideal=val,**files)
                    rows.append(row);out.write_text(json.dumps(rows,indent=2));print(d["backend"],obj,b,row["resources"],[z["failures"] for z in r],flush=True)
    return rows
if __name__=="__main__":test_transfer(sys.argv[1],Path(sys.argv[2]))
