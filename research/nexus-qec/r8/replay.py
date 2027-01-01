"""Reconcile native R8 projection byte-for-byte with frozen R7 graph identity."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from certificate import B0,B1,projection_meta,require,ROOT


def graph_hash(folder,receipt):
    nd,phys,_,ne,_,entries=projection_meta(folder/"projection.bin")
    keys=np.asarray(entries["key"])
    a=(keys>>np.uint64(32)).astype(np.uint32)
    b=(keys&np.uint64(0xffffffff)).astype(np.uint32)
    boundary=b>=B0
    boundary_ids=np.arange(nd,nd+int(boundary.sum()),dtype=np.uint32)
    original_b=b.copy();original_b[boundary]=boundary_ids
    rank=np.where(boundary,b.astype(np.uint64)-np.uint64(B0),
                  b.astype(np.uint64)+2)
    order=np.argsort((a.astype(np.uint64)<<np.uint64(32))|rank)
    w={}
    for line in (folder/"weights.txt").read_text().splitlines():
        p,i,j=map(int,line.split());w[p]=(i,j)
    fields=dict(basis=receipt["basis"],distance=receipt["distance"],
                vertices=nd+len(boundary_ids),
                boundary0=boundary_ids[b[boundary]==B0].tolist(),
                boundary1=boundary_ids[b[boundary]==B1].tolist(),
                projected_detectors=nd,edge_q_denominator=15000,
                physical_qubits=phys,circuit_sha256=receipt["circuit_sha256"],
                physical_location_census=receipt["locations"])
    h=hashlib.sha256();h.update(b"{")
    for k,key in enumerate(sorted(set(fields)|{"graph"})):
        if k:h.update(b",")
        h.update(json.dumps(key,separators=(",",":")).encode()+b":")
        if key!="graph":
            h.update(json.dumps(fields[key],separators=(",",":"),sort_keys=True).encode())
            continue
        h.update(b"[")
        for start in range(0,ne,20000):
            ix=order[start:start+20000]
            rows=[]
            for x,y,z,p in zip(a[ix].tolist(),original_b[ix].tolist(),b[ix].tolist(),
                               entries["num"][ix].tolist()):
                rows.append([x,y,int(z==B1),p,*w[p]])
            if start:h.update(b",")
            h.update(json.dumps(rows,separators=(",",":"))[1:-1].encode())
        h.update(b"]")
    h.update(b"}")
    return h.hexdigest()


def verify(folder,receipt):
    basis=receipt["basis"]
    old=json.loads((ROOT/f"r7/evidence/high-distance-{basis}.json").read_text())
    require(receipt["distance"]==101 and receipt["circuit_sha256"]==old["circuit_sha256"],
            "R7 circuit mismatch")
    graph=graph_hash(folder,receipt)
    require(graph==old["graph_sha256"],"R7 weighted graph mismatch")
    return dict(basis=basis,distance=101,graph_sha256=graph,
                circuit_sha256=receipt["circuit_sha256"],exact_R7_graph_match=True)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--folder",type=Path,required=True)
    p.add_argument("--receipt",type=Path,required=True);a=p.parse_args()
    print(json.dumps(verify(a.folder,json.loads(a.receipt.read_text())),indent=2))
