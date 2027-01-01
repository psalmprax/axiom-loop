"""Hardware-native static bridge routing and exact code geometry discovery."""
from __future__ import annotations

from collections import Counter,defaultdict,deque
from functools import lru_cache
import argparse,fcntl,hashlib,json,math,random,sys
from pathlib import Path
import numpy as np
import stim
from qiskit import QuantumCircuit,qpy,transpile
from qiskit.quantum_info import Operator
from qiskit.transpiler import CouplingMap
from qiskit_aer import AerSimulator

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"r9"))
from hardware import native,require
from export import qiskit_circuit,write_qpy,digest
from snapshot import GATES,QUBITS,NUM,available,build_target,check_target,timed_idle,audit_counts
from scientia_x.hardware_layout_search import search,score
from axiom_gtc.hardware_css_geometry import certificate,steane,basis_frontier
from axiom_gtc.sparse_geometry_qec import css_from_rows

BIN=HERE/"binaries"

@lru_cache(maxsize=1)
def network():
    pairs={}
    for (name,ids),p in GATES.items():
        if name=="ecr" and available(name,ids,p):
            a,b=ids
            key=tuple(sorted(ids))
            rank=(p["gate_error"],p["gate_length"],ids)
            if key not in pairs or rank<pairs[key]:pairs[key]=rank
    adj=defaultdict(set)
    for a,b in pairs:adj[a].add(b);adj[b].add(a)
    components=[];seen=set()
    for a in sorted(adj):
        if a in seen:continue
        q=[a];seen.add(a)
        for v in q:
            for w in sorted(adj[v]-seen):seen.add(w);q.append(w)
        components.append(q)
    ids=tuple(sorted(max(components,key=len)))
    # BFS shortest-hop paths; calibrated edge quality deterministically breaks
    # local traversal ties. Costs computed from the actual bridge witness.
    paths={}
    count=np.zeros((NUM,NUM),dtype=np.int64)
    quality=np.zeros((NUM,NUM),dtype=np.int64)
    for a in ids:
        q=[a];prev={a:None}
        for v in q:
            for w in sorted(adj[v],key=lambda w:(pairs[tuple(sorted((v,w)))][0],w)):
                if w not in prev:prev[w]=v;q.append(w)
        for b in ids:
            if b==a:continue
            if (b,a) in paths:p=paths[b,a][::-1]
            else:
                p=[b]
                while p[-1]!=a:p.append(prev[p[-1]])
                p=p[::-1]
            paths[a,b]=p
            g=bridge(p)
            count[a,b]=len(g)
            quality[a,b]=sum(1000+round(1e6*pairs[tuple(sorted(e))][0]) for e in g)
    require(np.array_equal(count,count.T) and np.array_equal(quality,quality.T),"symmetric placement costs")
    return ids,pairs,paths,count,quality


def bridge(path):
    if len(path)<2 or len(set(path))!=len(path):raise ValueError("invalid bridge path")
    L=len(path)-1
    if L==1:return [(path[0],path[1])]
    indices=[*range(L),*range(L-2,-1,-1),*range(1,L),*range(L-2,0,-1)]
    return [(path[i],path[i+1]) for i in indices]


def verify_bridge(path):
    rows={q:1<<i for i,q in enumerate(path)}
    initial=rows.copy()
    for a,b in bridge(path):rows[b]^=rows[a]
    initial[path[-1]]^=initial[path[0]]
    require(rows==initial,"dirty intermediate not restored")
    return True


@lru_cache(maxsize=3)
def template(reverse=False):
    """Build and independently check a native directed-ECR CX template."""
    qc=QuantumCircuit(2);qc.cx(int(reverse),1-int(reverse))
    out=transpile(qc,basis_gates=["id","rz","sx","x","ecr"],coupling_map=CouplingMap([[0,1]]),
                  optimization_level=0,initial_layout=[0,1],routing_method="none",seed_transpiler=19)
    require(Operator(out).equiv(Operator(qc)),"CX template unitary")
    ops=[(op.operation,tuple(out.find_bit(q).index for q in op.qubits)) for op in out.data]
    require(sum(o.name=="ecr" for o,_ in ops)==1 and
            all(q==(0,1) for o,q in ops if o.name=="ecr"),"native ECR direction")
    return ops


def append_h(qc,q):
    # RZ(pi/2) SX RZ(pi/2) equals H up to phase.
    qc.rz(math.pi/2,q);qc.sx(q);qc.rz(math.pi/2,q)


@lru_cache(maxsize=1)
def clifford_words():
    import heapq
    generators=[("rz",math.pi/2,"S",0),("rz",-math.pi/2,"S_DAG",0),("rz",math.pi,"Z",0),
                ("sx",None,"SQRT_X",1),("x",None,"X",1)]
    start=stim.Tableau(1);out={};heap=[(0,0,(),str(start),start)]
    while heap:
        pulse,length,word,key,t=heapq.heappop(heap)
        if key in out:continue
        out[key]=(word,pulse,length)
        for j,(_,_,gate,w) in enumerate(generators):
            nxt=t.then(stim.Tableau.from_named_gate(gate))
            if str(nxt) not in out:heapq.heappush(heap,(pulse+w,length+1,word+(j,),str(nxt),nxt))
    require(len(out)==24,"complete single-qubit Clifford group")
    return generators,out


def compact_single_qubit(qc):
    generators,words=clifford_words()
    out=QuantumCircuit(qc.num_qubits,qc.num_clbits)
    pending={};original=Counter()
    def flush(i):
        if i not in pending:return
        t=pending.pop(i)
        word,pulse,length=words[str(t)]
        verify=stim.Tableau(1)
        for j in word:
            name,angle,gate,_=generators[j]
            verify=verify.then(stim.Tableau.from_named_gate(gate))
            if name=="rz":out.rz(angle,i)
            elif name=="sx":out.sx(i)
            else:out.x(i)
        require(verify==t,"Clifford compression mismatch")
    for op in qc.data:
        name=op.operation.name
        ids=[qc.find_bit(q).index for q in op.qubits]
        if name in {"rz","sx","x","id"}:
            original[name]+=1;idx=ids[0]
            if name=="rz":
                a=float(op.operation.params[0]);k=round(a/(math.pi/2))
                require(math.isclose(a,k*math.pi/2,abs_tol=1e-8),"non-Clifford RZ")
                gate={0:"I",1:"S",2:"Z",3:"S_DAG"}[k%4]
            else:gate={"sx":"SQRT_X","x":"X","id":"I"}[name]
            if gate!="I":pending[idx]=pending.get(idx,stim.Tableau(1)).then(stim.Tableau.from_named_gate(gate))
        else:
            for i in ids:flush(i)
            out.append(op.operation,ids,[qc.find_bit(c).index for c in op.clbits])
    for i in sorted(pending):flush(i)
    out.metadata=qc.metadata
    return out,dict(original)


def interactions(qc):
    e=Counter(tuple(sorted(qc.find_bit(q).index for q in op.qubits))
              for op in qc.data if op.operation.name=="cx")
    return [(a,b,w) for (a,b),w in sorted(e.items())]


def propose(src,budget=25000,seeds=(19,719,2219,3219),refine=False):
    qc,_=qiskit_circuit(src);e=interactions(qc)
    ids,pairs,paths,count,quality=network()
    require(qc.num_qubits<=len(ids),"device largest connected component too small")
    rows=[]
    for i,seed in enumerate(seeds):
        # Clustered, deterministic initial patch; independent random ordering.
        root=ids[seed%len(ids)]
        near=sorted(ids,key=lambda x:(len(paths[root,x]) if x!=root else 0,x))[:qc.num_qubits]
        random.Random(seed).shuffle(near)
        for name,c in (("count",count),("calibrated",quality)):
            r=search(e,c,ids,qc.num_qubits,seed,budget,near)
            p=r["mapping"]
            r.update(objective=name,actual_cx_count=score(p,e,count),calibrated_cost=score(p,e,quality))
            rows.append(r)
    if refine:
        # Additional fixed-budget refinement of previously selected candidates;
        # never replace with a worse exact score.
        for name,c,key in (("count",count,"actual_cx_count"),("calibrated",quality,"calibrated_cost")):
            best=min(rows,key=lambda a:a[key])
            for seed in (4219,5219,6219,7219):
                r=search(e,c,ids,qc.num_qubits,seed,budget,best["mapping"])
                r.update(objective=name+"-refine",actual_cx_count=score(r["mapping"],e,count),calibrated_cost=score(r["mapping"],e,quality))
                rows.append(r);best=min((best,r),key=lambda a:a[key])
    # Keep one best gate-count and one best calibrated candidate, not falsely
    # claiming global optimality.
    chosen=[]
    for key in ("actual_cx_count","calibrated_cost"):
        best=min(rows,key=lambda r:(r[key],r["actual_cx_count"],r["calibrated_cost"],r["mapping"]))
        if best["mapping"] not in [r["mapping"] for r in chosen]:chosen.append(best)
    return dict(proposals=rows,chosen=chosen,total_proposal_budget=len(rows)*budget,
                original_cx=sum(w for _,_,w in e),logical_qubits=qc.num_qubits)


def lower(src,placement):
    ideal,_=qiskit_circuit(src)
    ids,pairs,paths,count,quality=network()
    require(len(placement)==ideal.num_qubits and len(set(placement))==len(placement)
            and set(placement)<=set(ids),"invalid placement")
    ed=interactions(ideal)
    touched=set(placement)
    for a,b,_ in ed:touched.update(paths[placement[a],placement[b]])
    qc=QuantumCircuit(NUM,ideal.num_clbits)
    # Physical spectators are reset once; the bridge is nevertheless proved
    # on arbitrary dirty inputs. Keep spectators in full idle accounting.
    extras=sorted(touched-set(placement))
    if extras:qc.reset(extras);qc.barrier(sorted(touched))
    for op in ideal.data:
        name=op.operation.name
        qs=[placement[ideal.find_bit(q).index] for q in op.qubits]
        cs=[ideal.find_bit(c).index for c in op.clbits]
        if name=="barrier":qc.barrier(sorted(touched))
        elif name=="h":append_h(qc,qs[0])
        elif name=="reset":qc.reset(qs[0])
        elif name=="measure":qc.measure(qs[0],cs[0])
        elif name=="cx":
            path=paths[tuple(qs)]
            verify_bridge(path)
            for a,b in bridge(path):
                x,y=pairs[tuple(sorted((a,b)))][2]
                for gate,which in template(a!=x):
                    qc.append(gate,[(x,y)[j] for j in which])
        else:raise ValueError(name)
    qc,before=compact_single_qubit(qc)
    target=build_target();check_target(qc,target)
    require(qc.count_ops().get("ecr",0)==score(placement,ed,count),"ECR count parity")
    qc.metadata=dict(mapping=list(placement),used_physical=sorted(touched),scope="historical Sherbrooke native ECR templates; no live validation")
    _,res=timed_idle(qc,False)
    require(res["used_qubits"]==len(touched),"physical resource census")
    res["precompact_single_qubit_counts"]=before
    return qc,res


def code_memory(code,basis,rounds=3,reverse=False):
    """Actual repeated CSS check circuit, X/Z extraction serialized by type.
    Rank/distance is algebraically checked separately; hook faults are not assumed absent.
    """
    s=css_from_rows(code["n"],code["sx"],code["sz"])
    n=code["n"];sx=code["sx"];sz=code["sz"]
    rows=[("x",r) for r in sx]+[("z",r) for r in sz]
    require(code["k"]==1,"one logical memory only")
    # MultiCSSCode field names are verified on the installed companion.
    logical=s.lx if hasattr(s,"lx") else s.logical_x
    if basis=="z":logical=s.lz if hasattr(s,"lz") else s.logical_z
    if isinstance(logical,(tuple,list)):logical=logical[0]
    c=stim.Circuit()
    for q in range(n+len(rows)):c.append("QUBIT_COORDS",[q],[2*q,0])
    c.append("RX" if basis=="x" else "R",list(range(n)))
    for i,(b,r) in enumerate(rows):c.append("RX" if b=="x" else "R",[n+i])
    c.append("TICK");prev={}
    for _ in range(rounds):
        for kind in "xz":
            edges=[(n+i,q) if kind=="x" else (q,n+i) for i,(b,r) in enumerate(rows) if b==kind
                   for q in (reversed(range(n)) if reverse else range(n)) if r>>q&1]
            while edges:
                used=set();remaining=[];flat=[]
                for a,b in edges:
                    if a in used or b in used:remaining.append((a,b))
                    else:used.update((a,b));flat.extend((a,b))
                c.append("CX",flat);c.append("TICK");edges=remaining
            current={}
            for i,(b,r) in enumerate(rows):
                if b!=kind:continue
                k=c.num_measurements;current[i]=k
                c.append("MRX" if b=="x" else "MR",[n+i])
            for i,k in current.items():
                if i in prev or kind==basis:
                    rec=[k]+([prev[i]] if i in prev else [])
                    c.append("DETECTOR",[stim.target_rec(v-c.num_measurements) for v in rec])
            prev.update(current);c.append("TICK")
    offset=c.num_measurements
    c.append("MX" if basis=="x" else "M",list(range(n)))
    for i,(b,r) in enumerate(rows):
        if b==basis:c.append("DETECTOR",[stim.target_rec(prev[i]-c.num_measurements)]+
                     [stim.target_rec(offset+j-c.num_measurements) for j in range(n) if r>>j&1])
    c.append("OBSERVABLE_INCLUDE",[stim.target_rec(offset+j-c.num_measurements) for j in range(n) if logical>>j&1],[0])
    c.detector_error_model()
    return c


def rotated_geometry():
    c=native("x",3)
    coords=c.get_final_qubit_coordinates()
    data=sorted(q for q,(x,y) in coords.items() if x%2 and y%2)
    checks=set(coords)-set(data)
    logical_indices={q:i for i,q in enumerate(data)}
    cx=defaultdict(set);xs=set()
    for op in c.without_noise().flattened():
        if op.name=="CX":
            ids=[t.value for t in op.targets_copy()]
            for a,b in zip(ids[::2],ids[1::2]):
                if a in checks:xs.add(a);cx[a].add(b)
                elif b in checks:cx[b].add(a)
    sx=[sum(1<<logical_indices[q] for q in cx[a]) for a in sorted(xs)]
    sz=[sum(1<<logical_indices[q] for q in cx[a]) for a in sorted(checks-xs)]
    return certificate(len(data),sx,sz)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--budget",type=int,default=30000)
    p.add_argument("--distances",type=int,nargs="+",default=[3,5,7])
    a=p.parse_args();BIN.mkdir(exist_ok=True)
    # Single writer and durable checkpoints for candidate results.
    a.out.parent.mkdir(parents=True,exist_ok=True)
    lock=a.out.with_suffix(".lock")
    with lock.open("a+b") as h:
        fcntl.flock(h,fcntl.LOCK_EX|fcntl.LOCK_NB)
        r=rotated_geometry()
        g=steane()
        portfolio=dict(rotated=r,steane=g,rotated_basis=basis_frontier(r["n"],r["sx"],r["sz"]),
                       steane_basis=basis_frontier(g["n"],g["sx"],g["sz"]))
        rows=[]
        sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
        for name,d in [("rotated",d) for d in a.distances]+[("steane",3)]:
            # Placement training is X only; verify X and Z on frozen placement.
            src=native("x",d) if name=="rotated" else code_memory(g,"x")
            cfg=propose(src,a.budget,refine=(name=="rotated" and d==3))
            print(name,d,[(x["actual_cx_count"],x["calibrated_cost"]) for x in cfg["chosen"]],flush=True)
            for i,candidate in enumerate(cfg["chosen"]):
                for b in "xz":
                    src=native(b,d) if name=="rotated" else code_memory(g,b)
                    qc,res=lower(src,candidate["mapping"])
                    stem=f"{name}-{b}{d}-p{i}"
                    fn=BIN/(stem+".qpy")
                    sha=write_qpy(qc,fn)
                    # Verify every frozen native binary before using it.
                    counts=sim.run(qc,shots=32 if d>3 else 128,seed_simulator=927+d).result().get_counts()
                    val=audit_counts(src,counts)
                    require(not val["raw_observable_flips"] and not val["raw_syndrome_shots"],"ideal routed replay")
                    orig,_=qiskit_circuit(src)
                    rows.append(dict(name=name,distance=d,basis=b,candidate=i,placement=candidate,
                                     search_budget=cfg["total_proposal_budget"],source_cx=orig.count_ops()["cx"],
                                     native_counts=dict(qc.count_ops()),resources=res,ideal=val,
                                     file=fn.name,file_sha256=sha,source_sha256=hashlib.sha256(str(src).encode()).hexdigest()))
                    print(stem,qc.count_ops().get("ecr"),res["asap_duration_ns"],flush=True)
                payload=dict(scope="Exact native bridge construction; historical snapshot; ideal simulation; bounded placement search.",geometry=portfolio,rows=rows)
                temp=a.out.with_suffix(".tmp");temp.write_text(json.dumps(payload,indent=2)+"\n");temp.replace(a.out)
if __name__=="__main__":main()
