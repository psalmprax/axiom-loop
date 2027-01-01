"""Conservative single-edge Chernoff path upper bound on the actual R6 graph.

Scale step k by (r/S)**(k-1), where r is the exact integer upper
nonbacktracking row norm. Upward integer rounding in that moving scale
keeps tiny tails representable. Independent-location negative association
and the projected MWPM failure witness are the unchanged R2/R6 argument.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import struct
import sys
import subprocess
import tempfile
from collections import deque
import numpy as np
from logical import ROOT,require

S=10**9
HERE=Path(__file__).resolve().parent


def bound(g,steps=384):
    n=g["vertices"]
    a,z=set(g["boundary1"]),set(g["boundary0"])
    require(a and z and a.isdisjoint(z),"terminal sets")
    boundary=a|z
    checked={}
    adj=[[] for _ in range(n)]
    seen=set()
    row=np.zeros(n,dtype=np.int64)
    with tempfile.TemporaryDirectory() as work:
        file=Path(work)/"graph.bin"
        with file.open("wb") as fd:
            fd.write(struct.pack("<QQ",n,2*len(g["graph"])))
            fd.write(np.array([1 if i in a else 2 if i in z else 0 for i in range(n)],dtype="<u8").tobytes())
            for i,j,label,num,w,top in g["graph"]:
                require(0<=i<j<n and (i,j) not in seen and 0<num<7500 and 0<top<S and 0<w<1000,"edge")
                require((j in a)==bool(label) and i not in boundary and
                        ((j in boundary) == (j>=g["projected_detectors"])),"boundary label")
                seen.add((i,j))
                adj[i].append(j)
                adj[j].append(i)
                row[i]+=top;row[j]+=top
                if (num,w,top) not in checked:
                    p=Fraction(num,g["edge_q_denominator"])
                    x=Fraction(101,100)**w
                    f=(1-p)/x+p*x
                    require(Fraction(top-1,S)<f<=Fraction(top,S),"Markov factor")
                    checked[num,w,top]=True
                fd.write(struct.pack("<QQQ",i,j,top))
        require(all(len(adj[i])==1 for i in boundary),"terminal degree")
        distances={i:0 for i in a}
        queue=deque(a)
        while queue:
            i=queue.popleft()
            for j in adj[i]:
                if j not in distances:
                    distances[j]=distances[i]+1
                    queue.append(j)
        shortest=min(distances[x] for x in z)
        require(shortest>=g["distance"],"shortest logical witness")
        r=max(int(row[j])-top for i,j,_,_,_,top in g["graph"])
        r=max(r,max(int(row[i])-top for i,j,_,_,_,top in g["graph"]))
        require(0<r<S,"nonbacktracking contraction")
        del seen,adj,distances
        binary=Path(work)/"walk"
        subprocess.run(["g++","-O3","-std=c++17",str(HERE/"walk.cpp"),"-o",str(binary)],check=True)
        lines=subprocess.check_output([str(binary),str(file),str(steps)],text=True).splitlines()
    native_r,scale=map(int,lines[0].split())
    require(native_r==r and scale==10**32 and len(lines)==steps+1,"native header")
    ratio=Fraction(r,S)
    finite=Fraction(0)
    factor=Fraction(1,scale)
    for k,line in enumerate(lines[1:],1):
        term,frontier=map(int,line.split())
        require(0<=term<=frontier and (k>=shortest or term==0),"native mass")
        finite+=term*factor
        if k<steps:
            factor*=ratio
    tail=frontier*factor*ratio/(1-ratio)
    upper=min(Fraction(1),finite+tail)
    return dict(basis=g["basis"],distance=g["distance"],physical_qubits=g["physical_qubits"],
                steps=steps,shortest_path=shortest,row_norm=str(ratio),finite=str(finite),
                tail=str(tail),risk_upper=str(upper),union_10M=float(min(1,10**7*upper)),
                recurrence_sha256=hashlib.sha256("\n".join(lines).encode()).hexdigest())


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--graph",type=Path)
    parser.add_argument("--distance",type=int)
    parser.add_argument("--basis",choices="xz",default="x")
    parser.add_argument("--steps",type=int,default=384)
    args=parser.parse_args()
    if args.graph:
        raw=args.graph.read_bytes()
        g=json.loads(raw)
    else:
        sys.path.insert(0,str(ROOT/"qos-nexus-qec-r5/extraction"))
        from schedule import optimized_circuit
        from pair_projection import project_locations,graph
        require(args.distance and args.distance%2 and 3<=args.distance<=121,"distance")
        print(f'Building actual {args.basis} circuit at d={args.distance}',file=sys.stderr,flush=True)
        c,counts=optimized_circuit(args.basis,args.distance)
        c.without_noise().detector_error_model()
        print('Enumerating actual categorical fault alternatives',file=sys.stderr,flush=True)
        q,ids,info,_=project_locations(c,lambda row: None)
        print(f'Building exact weighted graph: {len(q)} edges',file=sys.stderr,flush=True)
        edges,n,z,a,_=graph(q,len(ids))
        g=dict(graph=edges,vertices=n,boundary0=z,boundary1=a,projected_detectors=len(ids),
               edge_q_denominator=15000,basis=args.basis,distance=args.distance,
               physical_qubits=len(c.get_final_qubit_coordinates()),circuit_sha256=hashlib.sha256(str(c).encode()).hexdigest(),
               physical_location_census=counts)
        del c,q,ids
        raw=json.dumps(g,sort_keys=True,separators=(",",":")).encode()
    print('Running scaled exact recurrence',file=sys.stderr,flush=True)
    report=bound(g,args.steps)
    report["graph_sha256"]=hashlib.sha256(raw).hexdigest()
    report["circuit_sha256"]=g.get("circuit_sha256")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
