"""Invoke the independent exact checker and remove only proved unguarded
CX/SWAP identities. Re-read all retained operation and operand bytes. KMB v2.
Refuse existing output paths; source and candidate remain separate.
"""
import argparse, collections, hashlib, json, struct, subprocess
from pathlib import Path
import numpy as np

def sha(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def parse(path):
    with open(path,'rb') as f:
        h=f.read(104);version,nq,nb,nr,*counts=struct.unpack_from('<4I9Q',h,16)
        if version!=2:raise ValueError("version")
        for _ in range(nr):
            k,n=struct.unpack('<QQ',f.read(16))
            if k!=0:raise ValueError("register section")
            f.seek(n,1)
        endreg=f.tell();sections={}
        while f.tell()<path.stat().st_size:
            k,n=struct.unpack('<QQ',f.read(16))
            if k in sections:raise ValueError("duplicate section")
            sections[k]=(f.tell(),n);f.seek(n,1)
        if f.tell()!=path.stat().st_size or set(sections)!=set(range(1,12)):raise ValueError("invalid sections")
    return h,counts,endreg,sections,nq
def splice(src,dst,proof):
    h,counts,endreg,secs,nq=parse(src)
    if src.resolve()==dst.resolve() or dst.exists():raise ValueError("output must be new")
    op=np.memmap(src,dtype='u1',mode='r',offset=secs[1][0],shape=(counts[0],))
    events=np.loadtxt(proof,dtype=np.int64,ndmin=2)
    if events.size==0:raise ValueError("no proved identities")
    indices=events[:,0];allowed=np.array([33,34])
    if not (np.all(np.diff(indices)>0) and indices[0]>=0 and indices[-1]<len(op) and np.all(np.isin(events[:,1],allowed)) and np.array_equal(op[indices],events[:,1])):raise ValueError("unsupported identity proof")
    # Identify the corresponding operand ordinals of each deleted 2-ary gate.
    j=0;ordinals=[];prior=0
    for start in range(0,len(op),1<<22):
        stop=min(len(op),start+(1<<22));k=np.searchsorted(indices,stop)
        mask=(op[start:stop]&48)==32
        if k>j:
            prefix=np.cumsum(mask,dtype=np.int64)
            ordinals.extend((prior+prefix[indices[j:k]-start]-1).tolist())
        prior+=int(mask.sum());j=k
    if len(ordinals)!=len(indices):raise ValueError("ordinal count")
    drops={1:indices,5:np.array(ordinals),6:np.array(ordinals)}
    newcounts=counts[:];newcounts[0]-=len(indices);newcounts[2]-=len(indices)
    header=bytearray(h);struct.pack_into('<9Q',header,32,*newcounts)
    def retained(col,delete):
        j=0
        for start in range(0,len(col),1<<22):
            stop=min(len(col),start+(1<<22));k=np.searchsorted(delete,stop)
            chunk=col[start:stop]
            if j<k:
                mask=np.ones(len(chunk),bool);mask[delete[j:k]-start]=False;chunk=chunk[mask]
            yield chunk.tobytes();j=k
    def chunks(k):
        off,n=secs[k];dtype='u1' if k==1 or k not in drops else '<u4'
        col=np.memmap(src,dtype=dtype,mode='r',offset=off,shape=(n//np.dtype(dtype).itemsize,))
        yield from retained(col,drops.get(k,np.array([],dtype=np.int64)))
    with open(src,'rb') as f,open(dst,'xb') as g:
        g.write(header);f.seek(104);g.write(f.read(endreg-104))
        for k,(off,n) in sorted(secs.items()):
            size=1 if k==1 else 4
            g.write(struct.pack('<QQ',k,n-size*len(drops.get(k,[]))))
            for block in chunks(k):g.write(block)
    nh,nc,ne,ns,nq2=parse(dst)
    if nc!=newcounts or nq2!=nq or ne!=endreg:raise ValueError("header mismatch")
    with open(src,'rb') as a,open(dst,'rb') as b:
        a.seek(104);b.seek(104)
        if a.read(endreg-104)!=b.read(endreg-104):raise ValueError("register mismatch")
        for k in sorted(ns):
            b.seek(ns[k][0]);total=0
            for block in chunks(k):
                if b.read(len(block))!=block:raise ValueError("readback mismatch")
                total+=len(block)
            if total!=ns[k][1]:raise ValueError("size mismatch")
    return {"status":"PASS_EXACT_IDENTITY_PRUNING_AND_READBACK","source_sha256":sha(src),"candidate_sha256":sha(dst),"qubits":nq,"source_operations":counts[0],"candidate_operations":newcounts[0],"saved":len(indices),"removed_by_opcode":{int(k):int(v) for k,v in collections.Counter(events[:,1]).items()},"nonquantum_columns_byte_identical":True}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for x in ('checker','source','candidate','prefix'):p.add_argument(x)
    a=p.parse_args();prefix=Path(a.prefix)
    proof=str(prefix)+'.noops.tsv';intervals=str(prefix)+'.lifetimes.tsv'
    # Compiler may not supply its own list of supposedly removable gates.
    r=subprocess.run([a.checker,a.source,intervals,proof],check=True,capture_output=True,text=True)
    stats=json.loads(r.stderr.strip())
    result=splice(Path(a.source),Path(a.candidate),proof)
    if stats['identity_gates']!=result['saved'] or stats['costed_identity_gates']!=0:raise ValueError("checker/compiler disagreement")
    result["checker_stats"]=stats;result["checker_sha256"]=sha(a.checker);result["proof_sha256"]=sha(proof)
    Path(str(prefix)+'.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
