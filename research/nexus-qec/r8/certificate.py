"""Actual circuit enumeration + exact max-profile nonbacktracking certificate.

For each directed edge e=(u,v), W(e) sums upper weights of all walks from
v to a label-0 leaf, excluding immediate reversal. For every concrete
transition row retained in its class, a nonnegative vector V satisfying
V[class(e)] >= terminal(e) + sum(weight(f) * V[class(f)]) is an upper
bound by induction on maximum walk length. Starting masses at label-1
leaves give the complete path union bound. There is no fitted extrapolation
or recurrence truncation. Ordinary integer inequalities check the certificate.
"""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time

import numpy as np
import stim

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"r7"))
import logical
sys.path.insert(0,str(ROOT/"qos-nexus-qec-r5/extraction"))
from schedule import optimized_circuit
from pair_projection import project_locations, graph
from compact import optimized_compact

S=10**9
B0=0xfffffffe
B1=0xffffffff


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    with open(path,"rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def stim_sha(path):
    # Stim to_file appends a newline; canonical str(circuit) does not.
    h=hashlib.sha256()
    size=path.stat().st_size
    with path.open('rb') as f:
        remaining=size-1
        while remaining:
            chunk=f.read(min(remaining,1<<20))
            require(bool(chunk),'circuit hash read')
            h.update(chunk);remaining-=len(chunk)
        require(f.read()==b'\n','Stim final newline')
    return h.hexdigest()


def compile_native(folder):
    for name in ("project","quotient"):
        subprocess.run(["g++","-O3","-std=c++17",str(HERE/(name+".cpp")),
                        "-o",str(folder/name)],check=True)


def projection_meta(path):
    with path.open("rb") as f:
        nd,phys,all_det,nedges=struct.unpack("<IIIQ",f.read(20))
        c1,c3,c15,alts,zeros,weight=struct.unpack("<6Q",f.read(48))
    require(nd>0 and nedges>0 and phys>0 and alts==c1+3*c3+15*c15 and zeros<=alts,
            "projection census")
    require(path.stat().st_size==68+12*nd+12*nedges,"projection length")
    entries=np.memmap(path,dtype=np.dtype([("key","<u8"),("num","<u4")]),
                      offset=68+12*nd,shape=(nedges,),mode="r")
    return nd,phys,all_det,nedges,dict(domains=[c1,c3,c15],alternatives=alts,
                                      zero_alternatives=zeros,weight=weight),entries


def write_weights(entries,path):
    present=set()
    for start in range(0,len(entries),250000):
        present.update(map(int,np.unique(entries["num"][start:start+250000])))
    with path.open("w") as f:
        for num in sorted(present):
            require(0<num<7500,"weight domain")
            p=Fraction(num,15000)
            w=max(1,round(math.log(float((1-p)/p))/(2*math.log(1.01))))
            a=Fraction(101,100)**w
            factor=(1-p)/a+p*a
            top=(factor.numerator*S+factor.denominator-1)//factor.denominator
            require(Fraction(top-1,S)<factor<=Fraction(top,S),"Markov factor")
            f.write(f"{num} {w} {top}\n")


def verify_projection(c,path):
    nd,phys,all_det,nedges,meta,entries=projection_meta(path)
    q,ids,info,_=project_locations(c,lambda _:None)
    actual={}
    for row in entries:
        x=int(row["key"]);a,b=x>>32,x&0xffffffff
        actual[((a,) if b>=B0 else (a,b),int(b==B1))]=int(row["num"])
    require(actual==q and nd==len(ids) and all_det==c.num_detectors and
            phys==len(c.get_final_qubit_coordinates()),"projection mismatch")
    require(meta["domains"]==[info["categorical_location_counts"].get(k,0) for k in (1,3,15)]
            and meta["alternatives"]==info["total_alternatives"]
            and meta["zero_alternatives"]==info["zero_projected_alternatives"]
            and meta["weight"]==sum(q.values()),"categorical counts")
    return q,ids


def load_quotient(path):
    with path.open() as f:
        n,ne,nd,phys,shortest,r,first,nclass,nprofiles=map(int,f.readline().split())
        rows=[]
        for _ in range(nclass):
            terminal,initial,count,m=map(int,f.readline().split())
            require(terminal in (0,1) and 0<=initial and count>0 and m>0,"class")
            profiles=[]
            for _ in range(m):
                line=list(map(int,f.readline().split()))
                require(len(line)==1+2*line[0],"row length")
                p=tuple(zip(line[1::2],line[2::2]))
                require(all(0<=j<nclass and 0<w<=r for j,w in p) and
                        len({j for j,_ in p})==len(p) and sum(w for _,w in p)<=r,
                        "transition row")
                require(not terminal or not p,"terminal leaf")
                profiles.append(p)
            rows.append((terminal,initial,count,tuple(profiles)))
        require(not f.read().strip(),"trailing rows")
    require(0<r<S and first==sum(row[1] for row in rows) and
            sum(row[2] for row in rows)==2*ne and
            sum(len(row[3]) for row in rows)==nprofiles,"quotient census")
    return dict(vertices=n,edges=ne,projected_detectors=nd,physical_qubits=phys,
                shortest_path=shortest,row_norm=r,initial_weight=first,
                classes=nclass,profiles=nprofiles),rows


def verify_vector(rows,v,scale):
    require(type(scale) is int and scale>0 and len(v)==len(rows)
            and all(type(x) is int and x>=0 for x in v),"vector domain")
    for i,(terminal,_,_,profiles) in enumerate(rows):
        for p in profiles:
            require(S*(v[i]-terminal*scale)>=sum(w*v[j] for j,w in p),
                    "super-solution inequality")
    upper=Fraction(sum(row[1]*x for row,x in zip(rows,v)),S*scale)
    return min(Fraction(1),upper)


def solve(rows,d,max_iter=4000):
    # Inflated weights create checkable slack. Candidate search uses fixed
    # integers; the independent acceptance test uses original weights only.
    scale=10**max(100,2*d)
    v=[scale*row[0] for row in rows]
    inflate_num,inflate_den=10001,10000
    den=S*inflate_den
    terms=[]
    for i in range(1,max_iter+1):
        nv=[]
        for terminal,_,_,profiles in rows:
            subtotal=max(sum(w*v[j] for j,w in p) for p in profiles)
            nv.append(terminal*scale+(subtotal*inflate_num+den-1)//den)
        v=nv
        if i>=d and i%16==0:
            try:
                upper=verify_vector(rows,v,scale)
                return upper,v,scale,i
            except ValueError:
                pass
    raise RuntimeError("no verified super-solution within budget")


def native_source_ids():
    return {p:sha(HERE/p) for p in ("project.cpp","quotient.cpp","compact.py")}


def checkpoint(folder,basis,d,counts,expected):
    circuit=folder/"circuit.stim";projection=folder/"projection.bin"
    value=dict(basis=basis,distance=d,counts=counts,expected=expected,
               circuit_sha256=stim_sha(circuit),projection_sha256=sha(projection),
               native_source=native_source_ids())
    tmp=folder/"checkpoint.tmp"
    tmp.write_text(json.dumps(value,indent=2)+"\n")
    tmp.replace(folder/"checkpoint.json")
    return value


def finish(folder,cp,compare=False):
    basis,d=cp["basis"],cp["distance"]
    counts,expected=cp["counts"],cp["expected"]
    circuit=folder/"circuit.stim";projection=folder/"projection.bin"
    require(cp["native_source"]==native_source_ids() and cp["circuit_sha256"]==stim_sha(circuit)
            and cp["projection_sha256"]==sha(projection),"checkpoint identity")
    nd,phys,all_det,ne,meta,entries=projection_meta(projection)
    require(phys==expected["physical_qubits"] and all_det==expected["detectors"]
            and phys==2*d*d-1,"actual circuit identity")
    require(meta["domains"]==[counts["reset_locations"]+counts["readout_locations"],
                            counts["idle_tick_locations"]+counts["gate_1q_locations"],
                            counts["gate_2q_locations"]],"location count reconciliation")
    weights=folder/"weights.txt";write_weights(entries,weights);del entries
    quotient=folder/"quotient.txt"
    subprocess.run([str(folder/"quotient"),str(projection),str(weights),str(quotient),str(d)],check=True)
    stats,rows=load_quotient(quotient)
    require(stats["shortest_path"]>=d and stats["edges"]==ne,"graph identity")
    print("solving exact max-profile certificate",stats,file=sys.stderr,flush=True)
    upper,v,scale,iters=solve(rows,d)
    vector=folder/"vector.json"
    vector.write_text(json.dumps(dict(scale=str(scale),values=[str(x) for x in v]),separators=(",",":"))+"\n")
    vdata=json.loads(vector.read_text())
    require(verify_vector(rows,[int(x) for x in vdata["values"]],int(vdata["scale"]))==upper,
            "independent vector replay")
    result=dict(basis=basis,distance=d,**stats,locations=counts,census=meta,
                per_memory_upper=str(upper),union_10M=str(min(1,10**7*upper)),
                circuit_sha256=cp["circuit_sha256"],projection_sha256=cp["projection_sha256"],
                weights_sha256=sha(weights),quotient_sha256=sha(quotient),
                vector_sha256=sha(vector),iterations=iters,source_reference_checked=compare)
    print("verified",basis,d,float(min(1,10**7*upper)),file=sys.stderr,flush=True)
    return result


def run(basis,d,folder,compare=False,resume=False):
    require(basis in "xz" and type(d) is int and 3<=d<=301 and d%2==1,"distance")
    start=time.monotonic()
    folder=folder.resolve();folder.mkdir(parents=True,exist_ok=True)
    compile_native(folder)
    if resume:
        cp=json.loads((folder/"checkpoint.json").read_text())
        require(cp["basis"]==basis and cp["distance"]==d and not compare,"resume scope")
        return finish(folder,cp)
    compressed,counts=optimized_compact(basis,d)
    compressed.without_noise().detector_error_model()
    c=compressed.flattened()
    if compare:
        reference,refcounts=optimized_circuit(basis,d)
        require(c==reference and counts==refcounts,"compact schedule mismatch")
        del reference
    del compressed
    require(c.num_observables==1,"observable")
    expected=dict(measurements=c.num_measurements,detectors=c.num_detectors,
                  physical_qubits=len(c.get_final_qubit_coordinates()))
    print("actual circuit created",basis,d,expected,file=sys.stderr,flush=True)
    circuit=folder/"circuit.stim";c.to_file(circuit)
    if not compare:
        del c
    projection=folder/"projection.bin"
    subprocess.run([str(folder/"project"),str(circuit),str(projection)],check=True)
    if compare:
        verify_projection(c,projection)
        del c
    cp=checkpoint(folder,basis,d,counts,expected)
    result=finish(folder,cp,compare)
    print("elapsed",time.monotonic()-start,file=sys.stderr,flush=True)
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--basis",choices="xz",required=True)
    p.add_argument("--distance",type=int,required=True)
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--compare",action="store_true")
    p.add_argument("--resume",action="store_true")
    args=p.parse_args()
    print(json.dumps(run(args.basis,args.distance,args.work,args.compare,args.resume),indent=2))
