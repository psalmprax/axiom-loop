"""Joint CSS core reduction, exact dirty-tree synthesis, placement and X/Z evaluation."""
import sys,json,time,math,random,ctypes,hashlib,lzma
from pathlib import Path
import numpy as np
from collections import Counter
import stim
ROOT=Path(__file__).resolve().parent.parent;HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/"r12"),str(ROOT/"r11")]
from physical_search import route_network,resources,model,LABELS,read_binary,native,convert,network,check_target,build_target,require,gate_stream,source_path
from topology import template,append_h,compact_single_qubit,interactions,bridge
from export import qiskit_circuit
from qiskit import QuantumCircuit,qpy
from qiskit_aer import AerSimulator
from snapshot import GATES,QUBITS,NUM,audit_counts
from scipy.stats import beta
from scientia_x.hardware_parity_tree import route_star,groups,linear
from apedp_dyn.nexus_hardware_r13 import verify_block,verify_factors
from axiom_gtc.hardware_code_core import strip
from axiom_gtc.hardware_css_geometry import certificate
from apedp_dyn.nexus_hardware_r11 import verify_css_exact
from code_design import edges,scheduled
from faults import signatures,masks
from axiom_gtc.hardware_posterior import posterior
from projected_bound import choose
from axiom_gtc.hardware_mass_bound import projected_locations,quantize,dense_lower,dense_claim
from apedp_dyn.nexus_hardware_r11 import verify_dense_mass
from fractions import Fraction
from hardware import decoder as native_decoder
R12BIN=ROOT/"r12/binaries";BIN=HERE/"binaries"

def lower(src,p,net,policy=0,linear_output=False,edge_weights=None):
    ideal,_=qiskit_circuit(src)
    ids,pairs,paths,count,quality=net
    require(len(p)==ideal.num_qubits and len(set(p))==len(p) and set(p)<=set(ids),"layout")
    weights=edge_weights if edge_weights is not None else {e:round(50000+1e6*g[0]) for e,g in pairs.items()}
    blocks=[];buf=[];touched=set(p);unmerged=0;merged=0
    def flush():
        nonlocal unmerged,merged
        if not buf:return
        expected=[(p[a],p[b]) for a,b in buf]
        ops=[]
        for g in groups(buf,policy):
            fanout=len(g)>1 and len(set(a for a,b in g))==1
            if len(g)==1:fanout=False
            root=p[g[0][0] if fanout else g[0][1]]
            terms=[p[b if fanout else a] for a,b in g]
            terms=sorted(t for t,k in Counter(terms).items() if k%2)
            if terms:ops+=route_star(root,terms,paths,weights,fanout,orders=4)
        verify_block(NUM,expected,ops,pairs)
        unmerged+=sum(len(bridge(paths[a,b])) for a,b in expected);merged+=len(ops)
        touched.update(v for e in ops for v in e);blocks.append(("tree",ops,[]));buf.clear()
    for op in ideal.data:
        name=op.operation.name
        qs=[ideal.find_bit(q).index for q in op.qubits];cs=[ideal.find_bit(c).index for c in op.clbits]
        if name=="barrier":continue
        if name=="cx":buf.append(tuple(qs));continue
        flush();blocks.append((name,[p[q] for q in qs],cs))
    flush()
    qc=QuantumCircuit(NUM,ideal.num_clbits)
    for i in sorted(touched-set(p)):qc.reset(i)
    for name,qs,cs in blocks:
        if name=="tree":
            for a,b in qs:
                if linear_output:qc.cx(a,b);continue
                x,y=pairs[tuple(sorted((a,b)))][2]
                for gate,which in template(a!=x):qc.append(gate,[(x,y)[j] for j in which])
        elif name=="h":
            if linear_output:qc.h(qs[0])
            else:append_h(qc,qs[0])
        elif name=="reset":qc.reset(qs[0])
        elif name=="measure":qc.measure(qs[0],cs[0])
        else:raise ValueError(name)
    if not linear_output:
        qc,_=compact_single_qubit(qc);check_target(qc,build_target())
    qc.metadata=dict(mapping=list(p),scope="historical target; exact parity-tree lowering",unmerged_ecr=unmerged,tree_ecr=merged)
    require(qc.count_ops()["cx" if linear_output else "ecr"]==merged,"native ECR census")
    return qc

def load_annealer(lib):
    c=ctypes.CDLL(str(Path(lib).resolve()));fn=c.place
    i32=np.ctypeslib.ndpointer(np.int32,flags="C_CONTIGUOUS");i64=np.ctypeslib.ndpointer(np.int64,flags="C_CONTIGUOUS")
    fn.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_int,i32,i64,i64,i32,i32,ctypes.c_int,ctypes.c_uint64];fn.restype=ctypes.c_int64
    return fn

def placement(fn,src,net,steps,seed,objective="joint",initial=None):
    ideal,_=qiskit_circuit(src);e=np.asarray(interactions(ideal),dtype=np.int32);n=ideal.num_qubits
    ids,_,paths,count,quality=net;ids=list(ids);m=len(ids)
    c=np.ascontiguousarray((quality if objective=="joint" else count*50000)[np.ix_(ids,ids)],dtype=np.int64)
    measures=Counter(ideal.find_bit(op.qubits[0]).index for op in ideal.data if op.operation.name=="measure")
    # All coefficients are explicit search heuristics, not probabilities of
    # logical failure. Readout, local pulse quality, idle coherence penalized.
    unary=np.zeros((n,m),dtype=np.int64)
    for i in range(n):
        for j,q in enumerate(ids):
            r=QUBITS[q];me=(r["prob_meas0_prep1"]+r["prob_meas1_prep0"])/2
            unary[i,j]=round(4e6*me*measures[i]+3e8/min(r["T1"],r["T2"])+2e6*GATES["sx",(q,)]["gate_error"]) if objective=="joint" else 0
    rng=random.Random(seed)
    if initial is None:
        root=ids[seed%m];near=sorted(ids,key=lambda x:(len(paths[root,x]) if x!=root else 0,quality[root,x],x))[:n]
        rng.shuffle(near);initial=near
    st=np.array([ids.index(x) for x in initial],np.int32);out=np.empty(n,np.int32)
    value=int(fn(n,m,len(e),e,c,unary,st,out,steps,seed))
    score=int(sum(int(w)*int(c[out[a],out[b]]) for a,b,w in e)+sum(int(unary[i,x]) for i,x in enumerate(out)))
    require(score==value and len(set(out))==n,"native placement delta replay")
    return [ids[i] for i in out],score

def source(code,b):
    if code is None:return native(b,3)
    # Check order defines a commuting CSS extraction map; no schedule assumption.
    es=edges(code)
    return scheduled(code,b,[[e] for e in es])

def save(name,src,qc):
    import io
    f=BIN/f"{name}.qpy.xz";s=BIN/f"{name}.stim"
    mem=io.BytesIO();qpy.dump(qc,mem);raw=mem.getvalue();f.write_bytes(lzma.compress(raw,preset=6));s.write_text(str(src)+"\n")
    return dict(binary=f.name,source=s.name,qpy_sha256=hashlib.sha256(raw).hexdigest(),compressed_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),source_sha256=hashlib.sha256(s.read_bytes()).hexdigest())

def screen(qc,src,shots,seed):
    c=convert(qc,src);chosen=choose(c,min(10,c.num_detectors),shots)
    # Separate train/validation samples for the projection decision; exact
    # posterior or independently certified bound reserved for finalists.
    ds,y=c.compile_detector_sampler(seed=seed).sample(shots,separate_observables=True)
    mask=np.sum(ds[:,chosen].astype(np.int64)<<np.arange(len(chosen)),axis=1)
    n=1<<len(chosen);pop=np.bincount(mask+(y[:,0].astype(np.int64)*n),minlength=2*n).reshape(2,n)
    dec=(pop[1]>pop[0]);f=[]
    for j,label in enumerate(("nominal","overlap")):
        d,y=model(c,qc,label).compile_detector_sampler(seed=seed+171+j).sample(shots,separate_observables=True)
        a=np.sum(d[:,chosen].astype(np.int64)<<np.arange(len(chosen)),axis=1)
        f.append(int(np.count_nonzero(dec[a]!=y[:,0])))
    return dict(failures=f,shots=shots,resources=resources(qc))

def select_codes(summary):
    # All saved distance-4 witnesses; all low-edge n9/n11 witnesses up to
    # a deterministic bounded quota. Remove only exact tensor-product factors.
    cs=[c for c in summary["candidates"] if c["n"]==13 and min(c["dx"],c["dz"])>=4]
    for n in (7,9,11):
        a=sorted((c for c in summary["candidates"] if c["n"]==n and min(c["dx"],c["dz"])>=3),key=lambda c:(c["edges"],c["degree"],c["rank"]))
        cs+=a[:24]
    unique={};factor_count=0
    for c in cs:
        r=strip(c["n"],c["sx"],c["sz"]);verify_factors(c["n"],c["sx"],c["sz"],r)
        factor_count+=bool(r["factors"])
        k=(r["n"],tuple(r["sx"]),tuple(r["sz"]))
        row=dict(**r,dx=c["dx"],dz=c["dz"],k=1,rank=c["rank"],original_n=c["n"],edges=sum(v.bit_count() for v in (*r["sx"],*r["sz"])))
        unique.setdefault(k,row)
    return list(unique.values()),dict(input_witnesses=len(cs),distinct_core_bases=len(unique),factorized=factor_count)

def run(summary,lib,out,small_budget=12000):
    t=time.monotonic();fn=load_annealer(lib);BIN.mkdir(exist_ok=True)
    net=route_network(1,0,50000)
    codes,census=select_codes(summary);proposals=[];total_moves=0
    # Cheap native surrogate screening of all retained core bases; exact
    # routing/simulation only on a frozen bounded subset.
    for j,c in enumerate(codes):
        src=source(c,"x")
        p,score=placement(fn,src,net,small_budget,130000+j,"count")
        total_moves+=small_budget
        proposals.append((score,c,p))
    print("screened cores",census,"moves",total_moves,flush=True)
    candidates=[]
    for dist in (3,4):
        records=sorted([r for r in proposals if min(r[1]["dx"],r[1]["dz"])==dist],key=lambda r:(r[0],r[1]["edges"],r[1]["rank"]))
        for _,c,p in records[:8]:
            v=certificate(c["n"],c["sx"],c["sz"]);require((v["dx"],v["dz"])==(c["dx"],c["dz"]),"core distance")
            verify_css_exact(c["n"],c["sx"],c["sz"],1,c["dx"],c["dz"])
            candidates.append((f"css-{c['original_n']}-{c['rank']}",c,p))
    inc=read_binary(R12BIN/"r11-x.qpy.xz").metadata["mapping"]
    zp=read_binary(R12BIN/"p2-count-z.qpy.xz").metadata["mapping"]
    candidates += [("rot-inc",None,inc),("rot-z",None,zp)]
    # Multiple independent starts for rotated layout, calibrated unary objective.
    for j in range(16):
        p,v=placement(fn,native("x",3),net,100000,131000+j,"joint" if j%2 else "count")
        total_moves+=100000;candidates.append((f"rot-{j}",None,p))
    seen=set();rows=[];data={}
    # For each code, optimize and route with two different policy settings;
    # candidate maps identical across both bases.
    for j,(name,code,initial) in enumerate(candidates):
        for k in (0,1):
            p,score=placement(fn,source(code,"x"),net,60000,132000+j*2+k,"joint" if k else "count",initial)
            total_moves+=60000
            for policy in (0,1):
                key=(None if code is None else code["rank"],tuple(p),policy)
                if key in seen:continue
                seen.add(key);cfg=f"{name}-{k}-{policy}"
                qcs={};res={}
                for b in "xz":
                    src=source(code,b);qc=lower(src,p,net,policy)
                    qcs[b]=(src,qc);res[b]=screen(qc,src,4096,133100+(b=="z")*101)
                rec=dict(name=cfg,code=code,mapping=p,policy=policy,bases=res);rows.append(rec)
                data[cfg]=qcs
                print(cfg,[(r["resources"]["ecr"],r["failures"]) for r in res.values()],flush=True)
    def key(r):return sum(sum(x["failures"]) for x in r["bases"].values()),max(sum(x["failures"]) for x in r["bases"].values()),sum(x["resources"]["ecr"] for x in r["bases"].values())
    selected=[]
    for target in ("common","d4"):
        rs=[x for x in rows if target=="common" or (x["code"] and min(x["code"]["dx"],x["code"]["dz"])>=4)]
        selected.append(min(rs,key=key))
    # also freeze best rotated-only layout for stronger like-for-like admission
    selected.append(min((r for r in rows if r["code"] is None),key=key))
    chosen={x["name"]:x for x in selected}
    outdata=dict(scope="bounded joint core/layout/dirty-tree search; historical target, no physical measurements",census=census,total_placement_moves=total_moves,training=rows,selected=list(chosen),final=[])
    out.write_text(json.dumps(outdata,indent=2))
    sim=AerSimulator(method="stabilizer",max_parallel_threads=1)
    # Reference X/Z pair is R11 X and improved R12 Z; both exact same posterior
    # method for 24 or fewer detectors; for general codes use certified marginal.
    base={b:(native(b,3),read_binary(R12BIN/("r11-x.qpy.xz" if b=="x" else "p2-count-z.qpy.xz"))) for b in "xz"}
    data["incumbent-pair"]=base
    for name in ["incumbent-pair",*chosen]:
        for b in "xz":
            src,qc=data[name][b];c=convert(qc,src)
            val=audit_counts(src,sim.run(qc,shots=128,seed_simulator=134999).result().get_counts());require(val["raw_syndrome_shots"]==val["raw_observable_flips"]==0,"ideal replay")
            files=save(name+"-"+b,src,qc)
            locs,_,n,o=signatures(c)
            if n+o<=25:
                mat,dec,dist=posterior(locs,n,o);del mat
                full=dec
            else:full=None
            chosenbits=choose(c,min(12,n));decision=None;rr=[]
            for j,label in enumerate(LABELS):
                cc=model(c,qc,label);ll,_,nn,oo=signatures(cc);require(nn==n and oo==o==1,"signature")
                q=quantize(projected_locations(ll,n,chosenbits),1<<31);mass=dense_lower(q,len(chosenbits)+1,1<<31);m=1<<len(chosenbits)
                if decision is None:decision=(mass[m:]>mass[:m]).astype(np.uint8)
                claim=dense_claim(mass,decision,1<<31);verify_dense_mass(ll,n,chosenbits,q,decision,1<<31,claim)
                shots=65536;seed=134000+j*173+(b=="z")*101
                ds,y=cc.compile_detector_sampler(seed=seed).sample(shots,separate_observables=True)
                a=np.sum(ds[:,chosenbits].astype(np.int64)<<np.arange(len(chosenbits)),axis=1)
                f=int(np.count_nonzero(decision[a]!=y[:,0]))
                ffull=None if full is None else int(np.count_nonzero(full[np.asarray(masks(ds),dtype=np.int64)]!=y[:,0]))
                rr.append(dict(profile=label,shots=shots,seed=seed,projected_failures=f,full_failures=ffull,claim=claim,failure_upper=float(Fraction(claim["failure_upper"]))))
            rec=dict(name=name,basis=b,resources=resources(qc),ideal=val,detectors=n,chosen=chosenbits,decision_hex=decision.tobytes().hex(),rows=rr,**files)
            outdata["final"].append(rec);out.write_text(json.dumps(outdata,indent=2));print("final",name,b,rec["resources"],[(x["projected_failures"],x["full_failures"]) for x in rr],flush=True)
    # One-sided simultaneous intervals for all comparisons (2 bounds per stratum).
    results=outdata["final"];comparison=[];alpha=.05/(2*8*max(1,len(chosen)))
    for name in chosen:
        rs=[]
        for b in "xz":
            a=next(x for x in results if x["name"]=="incumbent-pair" and x["basis"]==b);c=next(x for x in results if x["name"]==name and x["basis"]==b)
            for x,y in zip(a["rows"],c["rows"]):
                use="full_failures" if y["full_failures"] is not None else "projected_failures"
                n=x["shots"];u=x[use];v=y[use]
                lo=0. if u==0 else float(beta.ppf(alpha,u,n-u+1));hi=1. if v==n else float(beta.ppf(1-alpha,v+1,n-v))
                rs.append(dict(basis=b,profile=x["profile"],method=use,baseline=u,candidate=v,baseline_lower=lo,candidate_upper=hi,separated=hi<lo,proof_bound_improves=y["failure_upper"]<x["failure_upper"]))
        common=all(x["separated"] and x["proof_bound_improves"] for x in rs)
        comparison.append(dict(name=name,strict_admission=common,rows=rs))
    outdata.update(comparisons=comparison,wall_seconds=time.monotonic()-t)
    out.write_text(json.dumps(outdata,indent=2))
    return outdata
if __name__=="__main__":
    run(json.loads(Path(sys.argv[1]).read_text()),sys.argv[2],Path(sys.argv[3]))
