"""Reproduce complete source-domain zero-effect gate deletion from independent
deterministic APEDP executable. Never trust a supplied list or a hash hit.
Source KMB-v2 is pinned; candidate is structurally checked column-by-column.
"""
import argparse,hashlib,json,struct,subprocess
from pathlib import Path
import numpy as np
SOURCE='a09c7289acd119a4d3832e0ae4a79a65904a2b798942966f1cbf2a56bd21f6b3'
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def parse(p):
    with open(p,'rb') as f:
        h=f.read(104);version,nq,nb,nr,*counts=struct.unpack_from('<4I9Q',h,16)
        if version!=2:raise ValueError('KMB v2')
        regs=[]
        for _ in range(nr):
            k,n=struct.unpack('<QQ',f.read(16))
            if k!=0:raise ValueError('register')
            regs.append(f.read(n))
        sections={}
        while f.tell()<p.stat().st_size:
            k,n=struct.unpack('<QQ',f.read(16));sections[k]=(f.tell(),n);f.seek(n,1)
        if set(sections)!=set(range(1,12)) or f.tell()!=p.stat().st_size:raise ValueError('sections')
    return h,nq,nb,nr,counts,regs,sections
def splice(src,dst,proof):
    h,nq,nb,nr,counts,regs,secs=parse(src)
    op=np.memmap(src,dtype='u1',mode='r',offset=secs[1][0],shape=(counts[0],))
    sites=np.asarray([r[0] for r in proof],dtype=np.int64)
    if not len(sites) or any(np.diff(sites)<=0) or sites[0]<0 or sites[-1]>=len(op):raise ValueError('positions')
    indices={1:sites,2:[],3:[],4:[],9:[]};prev=0;arity=cond=0
    cols={k:np.memmap(src,dtype='<u4',mode='r',offset=secs[k][0],shape=(secs[k][1]//4,)) for k in (2,3,4,9)}
    for row in proof:
        i,base,*q=row
        if base not in (48,49) or len(q)!=3 or op[i]&127!=base:raise ValueError('opcode')
        for s in range(prev,i,1<<22):
            v=op[s:min(s+(1<<22),i)]
            arity+=int(np.count_nonzero((v&48)==48));cond+=int(np.count_nonzero(v&128))
        if [int(cols[k][arity]) for k in (2,3,4)]!=q:raise ValueError('operand')
        for k in (2,3,4):indices[k].append(arity)
        if op[i]&128:indices[9].append(cond);cond+=1
        arity+=1;prev=i+1
    counts2=counts.copy();counts2[0]-=len(sites);counts2[1]-=len(sites);counts2[5]-=len(indices[9])
    header=bytearray(h);struct.pack_into('<9Q',header,32,*counts2)
    if dst.exists():raise FileExistsError(dst)
    with open(src,'rb') as inp,open(dst,'xb') as out:
        out.write(header)
        for reg in regs:out.write(struct.pack('<QQ',0,len(reg)));out.write(reg)
        for k,(off,n) in sorted(secs.items()):
            w=1 if k==1 else 4;drop=indices.get(k,[])
            out.write(struct.pack('<QQ',k,n-w*len(drop)));last=0
            for z in list(drop)+[n//w if k<=9 else n]:
                end=z*w if k<=9 else z
                inp.seek(off+last)
                while last<end:
                    b=inp.read(min(1<<22,end-last));out.write(b);last+=len(b)
                last=end+w
    _,a,b,c,co,re,cs=parse(dst)
    if (a,b,c,co,re)!=(nq,nb,nr,counts2,regs):raise ValueError('header mismatch')
    # Independent byte comparison of retained intervals; no untouched column may change.
    with open(src,'rb') as f,open(dst,'rb') as g:
        for k,(off,n) in sorted(secs.items()):
            w=1 if k==1 else 4;drop=indices.get(k,[]);last=0
            g.seek(cs[k][0]);assert cs[k][1]==n-w*len(drop)
            for x in list(drop)+[n//w if k<=9 else n]:
                end=x*w if k<=9 else x;f.seek(off+last)
                while last<end:
                    size=min(1<<22,end-last)
                    if f.read(size)!=g.read(size):raise ValueError('unexpected byte change')
                    last+=size
                last=end+w
    return {'status':'PASS_SOURCE_DOMAIN_EXACT_ZERO_AND_BINARY_SPLICE','source_sha256':sha(src),'candidate_sha256':sha(dst),'num_qubits':nq,'source_operations':counts[0],'candidate_operations':counts2[0],'removed_costed':len(sites),'removed_ccx':sum(x[1]==49 for x in proof),'removed_ccz':sum(x[1]==48 for x in proof),'proof_sites':proof,'unchanged_other_columns':True}
def main():
    a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('candidate',type=Path);a.add_argument('receipt',type=Path);a.add_argument('--checker',required=True);x=a.parse_args()
    if sha(x.source)!=SOURCE:raise ValueError('unpinned source')
    p=subprocess.run([x.checker,str(x.source)],check=True,text=True,capture_output=True)
    rows=[list(map(int,l.split())) for l in p.stdout.splitlines()]
    r=splice(x.source,x.candidate,rows);r['checker_sha256']=sha(Path(x.checker));r['checker_summary']=p.stderr.strip()
    x.receipt.write_text(json.dumps(r,indent=2)+'\n');print({k:v for k,v in r.items() if k!='proof_sites'},flush=True)
if __name__=='__main__':main()
