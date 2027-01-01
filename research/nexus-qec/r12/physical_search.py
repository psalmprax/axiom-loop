"""R12 historical-device physical optimization, frozen training and independent holdout."""
import sys,math,json,hashlib,time,argparse,heapq
from pathlib import Path
import numpy as np
import stim
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r11"))
from async_trial import relax,profile,source_path,gate_stream
from topology import compact_single_qubit,network,bridge,verify_bridge,lower,interactions,require
import topology
from campaign import read_binary
from snapshot import GATES,QUBITS,NUM,timed_idle,audit_counts,check_target,build_target
from hardware import native,decoder,upper95
from export import qiskit_circuit
from routed_stim import convert
from scientia_x.hardware_layout_search import search,score
from faults import signatures,masks
from axiom_gtc.hardware_posterior import posterior
from qiskit import qpy
from qiskit_aer import AerSimulator
HERE=Path(__file__).resolve().parent; BIN=HERE/"binaries"

def route_network(error_weight=1,duration_weight=0,gate_weight=1000):
    ids,pairs,paths0,_,_=network()
    adj={i:[] for i in ids}
    for (a,b),g in pairs.items():
        if a in adj and b in adj:
            w=max(1,round(gate_weight+error_weight*1e6*g[0]+duration_weight*g[1]))
            adj[a].append((b,w));adj[b].append((a,w))
    paths={};count=np.zeros((NUM,NUM),dtype=np.int64);quality=count.copy()
    # Endpoint edges cost twice, interior edges four times. Direct edge costs once.
    # Dijkstra in an expanded state: first hop has multiplier 2; interior 4;
    # candidate terminal hop multiplier 2. Positive weights imply simple optimum.
    for a in ids:
        h=[];best={};via={}
        for b,w in adj[a]:heapq.heappush(h,(2*w,(a,b),b))
        while h:
            v,p,b=heapq.heappop(h)
            if b in best:continue
            best[b]=v;via[b]=p
            for z,w in adj[b]:
                if z!=a:heapq.heappush(h,(v+4*w,p+(z,),z))
        for b in ids:
            if b<=a:continue
            candidates=[(w,(a,b)) for z,w in adj[a] if z==b]
            for z,w in adj[b]:
                if z!=a and z in via and b not in via[z]:candidates.append((best[z]+2*w,via[z]+(b,)))
            v,p=min(candidates)
            verify_bridge(p)
            costs=dict((tuple(sorted((i,j))),w) for i in adj for j,w in adj[i])
            assert v==sum(costs[tuple(sorted(e))] for e in bridge(p))
            paths[a,b]=p;paths[b,a]=p[::-1]
            count[a,b]=count[b,a]=len(bridge(p));quality[a,b]=quality[b,a]=v
    return ids,pairs,paths,count,quality

def compile_candidate(src,placement,net):
    # Reuse the existing independently checked native lowering, changing only
    # the explicit path witness. No global mutable state outside this call.
    old=topology.network
    try:
        topology.network=lambda:net
        qc,_=lower(src,placement)
    finally:topology.network=old
    qc,_=compact_single_qubit(relax(qc,"all"))
    check_target(qc,build_target())
    return qc

def overlaps(qc):
    avail=[0.]*qc.num_qubits;events=[]
    for op in qc.data:
        name=op.operation.name;ids=tuple(qc.find_bit(q).index for q in op.qubits)
        start=max((avail[i] for i in ids),default=0.)
        dur=0. if name=="barrier" else QUBITS[ids[0]]["readout_length"] if name=="measure" else GATES[name,ids]["gate_length"]
        if name=="ecr":events.append((start,start+dur,ids))
        for i in ids:avail[i]=start+dur
    _,pairs,_,_,_=network()
    adj=set(pairs)
    fractions=[]
    for i,(a,b,qs) in enumerate(events):
        # Union time of overlapping disjoint ECRs on adjacent couplers.
        intervals=[]
        for j,(u,v,rs) in enumerate(events):
            if i==j or set(qs)&set(rs) or not any(tuple(sorted((q,r))) in adj for q in qs for r in rs):continue
            lo,hi=max(a,u),min(b,v)
            if lo<hi:intervals.append((lo,hi))
        merged=[]
        for lo,hi in sorted(intervals):
            if merged and lo<=merged[-1][1]:merged[-1]=(merged[-1][0],max(hi,merged[-1][1]))
            else:merged.append((lo,hi))
        fractions.append(sum(v-u for u,v in merged)/(b-a))
    return fractions

def stress(c,qc,strength=.005):
    if not 0<=strength<=.1:raise ValueError("strength")
    fractions=overlaps(qc);out=stim.Circuit();i=0
    for op in profile(c,"drift"):
        out.append(op)
        if op.name=="CX":
            ids=[t.value for t in op.targets_copy()]
            for a,b in zip(ids[::2],ids[1::2]):
                p=strength*fractions[i];i+=1
                if p:out.append("E",[stim.target_z(a),stim.target_z(b)],p)
    assert i==len(fractions)
    return out

LABELS=("nominal","drift","correlated","overlap")
def model(c,qc,label):return stress(c,qc) if label=="overlap" else profile(c,label)
def resources(qc):
    _,r=timed_idle(qc,False)
    return dict(ecr=int(qc.count_ops()["ecr"]),qubits=r["used_qubits"],duration_ns=r["asap_duration_ns"],pulses=int(qc.count_ops().get("sx",0)+qc.count_ops().get("x",0)),overlap_ecr_fraction_sum=sum(overlaps(qc)))
def save(qc,cfg,b):
    p=BIN/f"{cfg}-{b}.qpy"
    with p.open("wb") as f:qpy.dump(qc,f)
    return p

def train_one(qc,b,shots):
    src=native(b,3);c=convert(qc,src);ref=decoder(src);rows={}
    for j,label in enumerate(LABELS):
        d,y=model(c,qc,label).compile_detector_sampler(seed=124120+j*103+(b=="z")).sample(shots,separate_observables=True)
        rows[label]=int(np.sum(ref.decode_batch(d)[:,0]!=y[:,0]))
    return dict(resources=resources(qc),failures=rows,shots=shots)

def experiment(out, budget=60000, shots=4096, holdout=32768):
    BIN.mkdir(exist_ok=True)
    src=native("x",3);ideal,_=qiskit_circuit(src);e=interactions(ideal)
    old={b:relax(read_binary(source_path(1,b)),"all") for b in "xz"}
    inc=old["x"].metadata["mapping"];ns=len(inc)
    nets=[network(),route_network(1,2,10000),route_network(1,0,50000)]
    proposed=[("r11",None,None),("compact",None,None)]
    receipts=[]
    for j,net in enumerate(nets):
        ids,_,_,count,quality=net
        for objective,cost in (("count",count),("quality",quality)):
            for seed in range(3):
                r=search(e,cost,ids,ns,121200+j*20+seed,budget,inc)
                r.update(net=j,objective=objective,ecr=score(r["mapping"],e,count),quality=score(r["mapping"],e,quality))
                receipts.append(r)
            selected=min([r for r in receipts if r["net"]==j and r["objective"]==objective],key=lambda r:r["cost"])
            proposed.append((f"p{j}-{objective}",selected["mapping"],net))
        proposed.append((f"inc-{j}",inc,net))
    train=[];seen=set()
    for name,p,net in proposed:
        qcs={}
        for b in "xz":
            if name=="r11":qc=old[b]
            elif name=="compact":qc,_=compact_single_qubit(old[b])
            else:qc=compile_candidate(native(b,3),p,net)
            qcs[b]=qc
        ident=tuple(str(gate_stream(qcs[b])) for b in "xz")
        if ident in seen:continue
        seen.add(ident)
        row=dict(name=name,mapping=qcs["x"].metadata["mapping"],bases={b:train_one(qcs[b],b,shots) for b in "xz"})
        for b in "xz":save(qcs[b],name,b)
        train.append(row)
        print("train",name,[(b,row["bases"][b]["resources"],row["bases"][b]["failures"]) for b in "xz"],flush=True)
    # Training only. Freeze two most promising nonbaseline candidates.
    def key(r):return sum(sum(v["failures"].values()) for v in r["bases"].values()),sum(v["resources"]["duration_ns"] for v in r["bases"].values())
    winners=["r11"]+[r["name"] for r in sorted([r for r in train if r["name"]!="r11"],key=key)[:2]]
    result=dict(scope="historical Sherbrooke calibration; overlap stress is hypothetical adjacent-coupler error, not measured crosstalk",proposals=receipts,training=train,selected=winners,holdout=[])
    out.write_text(json.dumps(result,indent=2))
    sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
    for name in winners:
        for b in "xz":
            qc=read_binary(BIN/f"{name}-{b}.qpy");src=native(b,3);c=convert(qc,src)
            locs,_,n,o=signatures(c);mat,dec,dist=posterior(locs,n,o);del mat
            rows=[]
            for j,label in enumerate(LABELS):
                seed=121299901+j*317+(b=="z")
                ds,y=model(c,qc,label).compile_detector_sampler(seed=seed).sample(holdout,separate_observables=True)
                f=int(np.sum(dec[np.asarray(masks(ds),dtype=np.int64)]!=y[:,0]))
                rows.append(dict(profile=label,seed=seed,shots=holdout,failures=f,upper95=upper95(f,holdout)))
            val=audit_counts(src,sim.run(qc,shots=128,seed_simulator=12331).result().get_counts())
            require(val["raw_syndrome_shots"]==val["raw_observable_flips"]==0,"ideal replay")
            p=BIN/f"{name}-{b}.qpy"
            rec=dict(name=name,basis=b,resources=resources(qc),qpy_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),distribution=dist,decision_sha256=hashlib.sha256(dec.tobytes()).hexdigest(),ideal=val,rows=rows)
            result["holdout"].append(rec);out.write_text(json.dumps(result,indent=2));print("holdout",name,b,rec["resources"],[r["failures"] for r in rows],flush=True)
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--budget",type=int,default=60000);a=p.parse_args()
    experiment(a.out,a.budget)
