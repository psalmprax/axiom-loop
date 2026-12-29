"""KMB v2 column splice for independently verified unconditional pair endpoints.

Native verifier must produce the deletion list; this module additionally
checks supported opcodes, sorted unique endpoints, source column counts,
unchanged register bytes, and exact retained-column readback.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import numpy as np
from omega_r9_prune_clean import parse, sha

UNITARY = (16,17,32,33,34,48,49,50)
ARITY_SECTIONS = {1:(7,),2:(5,6),3:(2,3,4)}

def splice(src:Path,dst:Path,proof:Path):
    h,counts,endreg,secs,nq=parse(src)
    if src.resolve()==dst.resolve() or dst.exists():raise ValueError("new output required")
    op=np.memmap(src,dtype="u1",mode="r",offset=secs[1][0],shape=(counts[0],))
    events=np.loadtxt(proof,dtype=np.int64,ndmin=2)
    if events.shape[1]!=2 or not len(events):raise ValueError("invalid proof shape")
    indices=events[:,0];codes=events[:,1]
    if not (np.all(np.diff(indices)>0) and indices[0]>=0 and indices[-1]<len(op) and np.all(np.isin(codes,UNITARY)) and np.array_equal(op[indices],codes)):
        raise ValueError("bad proof endpoints")
    ordinals={a:[] for a in ARITY_SECTIONS};prior={a:0 for a in ARITY_SECTIONS};j=0
    for start in range(0,len(op),1<<22):
        stop=min(len(op),start+(1<<22));k=np.searchsorted(indices,stop)
        arity=(op[start:stop]&48)//16
        for a in ARITY_SECTIONS:
            mask=arity==a
            if k>j:
                chosen=indices[j:k][(codes[j:k]&48)//16==a]
                if len(chosen):
                    prefix=np.cumsum(mask,dtype=np.int64)
                    ordinals[a].extend((prior[a]+prefix[chosen-start]-1).tolist())
            prior[a]+=int(mask.sum())
        j=k
    drops={1:indices}
    newcounts=counts[:];newcounts[0]-=len(indices)
    for a,cols in ARITY_SECTIONS.items():
        if prior[a]!=counts[4-a] or len(ordinals[a])!=np.count_nonzero(((codes&48)//16)==a):
            raise ValueError("column count")
        newcounts[4-a]-=len(ordinals[a])
        for col in cols:drops[col]=np.array(ordinals[a],dtype=np.int64)
    header=bytearray(h);struct.pack_into("<9Q",header,32,*newcounts)
    def retained(col,delete):
        j=0
        for start in range(0,len(col),1<<22):
            stop=min(len(col),start+(1<<22));k=np.searchsorted(delete,stop)
            chunk=col[start:stop]
            if j<k:
                keep=np.ones(len(chunk),bool);keep[delete[j:k]-start]=False;chunk=chunk[keep]
            yield chunk.tobytes();j=k
        if j!=len(delete):raise ValueError("trailing delete")
    def chunks(k):
        off,n=secs[k];dtype="u1" if k==1 or k not in drops else "<u4"
        col=np.memmap(src,dtype=dtype,mode="r",offset=off,shape=(n//np.dtype(dtype).itemsize,)) if n else np.empty(0,dtype=dtype)
        yield from retained(col,drops.get(k,np.array([],dtype=np.int64)))
    with src.open("rb") as f,dst.open("xb") as g:
        g.write(header);f.seek(104);g.write(f.read(endreg-104))
        for k,(off,n) in sorted(secs.items(),key=lambda x:x[1][0]):
            size=1 if k==1 else 4
            g.write(struct.pack("<QQ",k,n-size*len(drops.get(k,[]))))
            for block in chunks(k):g.write(block)
    nh,nc,ne,ns,nq2=parse(dst)
    if nc!=newcounts or nq2!=nq or ne!=endreg:raise ValueError("header mismatch")
    with src.open("rb") as a,dst.open("rb") as b:
        a.seek(104);b.seek(104)
        if a.read(endreg-104)!=b.read(endreg-104):raise ValueError("register mismatch")
        for k in sorted(ns):
            b.seek(ns[k][0]);total=0
            for block in chunks(k):
                if b.read(len(block))!=block:raise ValueError("retained bytes mismatch")
                total+=len(block)
            if total!=ns[k][1]:raise ValueError("size mismatch")
    return {"source_sha256":sha(src),"candidate_sha256":sha(dst),"proof_sha256":sha(proof),"qubits":nq,
        "source_operations":counts[0],"candidate_operations":newcounts[0],"saved":len(indices),
        "removed_by_opcode":{int(k):int(v) for k,v in Counter(codes).items()},
        "source_three_operand":counts[1],"candidate_three_operand":newcounts[1],"registered_and_nonquantum_columns_byte_identical":True}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("source","candidate","proof"):p.add_argument(k,type=Path)
    a=p.parse_args()
    print(json.dumps(splice(a.source,a.candidate,a.proof)))
