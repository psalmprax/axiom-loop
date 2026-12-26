"""Compile nonconflicting proved affine-prefix rematerializations into KMB v2.
The input proof must come from the pinned independent source-symbolic checker.
This code separately verifies source prefix structure and all serialized retained bytes.
"""
from collections import defaultdict
from pathlib import Path
import argparse, sys, json, struct, subprocess
import numpy as np
from omega_zero_splice import parse,sha,SOURCE

def load_rows(path,nq):
    out=[]
    for line in Path(path).read_text().splitlines():
        q,a,b,i,n,*tail=map(int,line.split());w=tuple(tail[:n]);d=tuple(tail[n+1:]);m=tail[n]
        if m!=len(d) or not 0<=q<nq or not a<i<b or not d or d[0]!=a or tuple(sorted(set(d)))!=d or d[-1]>=i or len(set(w))!=n or any(x<0 or x>nq or x==q for x in w) or n>m:raise ValueError('invalid proof row')
        out.append((q,a,b,i,w,d))
    return out

def select(rows,nq):
    chosen=[];byq=defaultdict(list);used=set()
    def contains(q,i):return any(a<=i<=m for a,m,*_ in byq[q])
    for r in sorted(rows,key=lambda r:(len(r[5])-len(r[4]),r[3]-r[1],-r[1]),reverse=True):
        q,a,b,i,w,d=r
        if used.intersection(d) or any(contains(v,i) for v in w if v<nq) or any(q in z[4] and a<=z[3]<=i for z in chosen):continue
        if any(a<=y and x<=i for x,y,*_ in byq[q]):continue
        byq[q].append((a,i));chosen.append(r);used.update(d)
    return sorted(chosen,key=lambda r:r[1])

def compile_file(src,dst,rows):
    h,nq,nb,nr,counts,regs,secs=parse(src)
    assert nq>0
    op=np.memmap(src,dtype='u1',mode='r',offset=secs[1][0],shape=(counts[0],))
    cols={k:np.memmap(src,dtype='<u4',mode='r',offset=secs[k][0],shape=(secs[k][1]//4,)) for k in range(2,8)}
    drop={i:q for q,a,b,m,w,ds in rows for i in ds};ins=defaultdict(list)
    for q,a,b,m,w,ds in rows:
        for v in w:ins[m].append((17,(q,)) if v==nq else (33,(v,q)))
    # Verify each delayed prefix contains only unguarded X/CX targeting its wire, and its materialization is the next touch.
    # All individual coordinates are mapped from source arity ordinals, not an edited gate array.
    positions=sorted({x for q,a,b,m,w,ds in rows for x in (a,m,*ds)})
    before={};last=0;ord=[0,0,0,0];depth=0
    for p in positions:
        for i in range(last,p,1<<21):
            v=op[i:min(i+(1<<21),p)];depth+=int(np.count_nonzero(v==129))-int(np.count_nonzero(v==1))
            for k in (1,2,3):ord[k]+=int(np.count_nonzero((v&48)==k*16))
        before[p]=(*ord,depth);last=p
    def gate(p,ords):
        o=int(op[p]);k=(o&48)//16;return o,tuple(int(cols[z][ords[k]]) for z in {0:[],1:[7],2:[5,6],3:[2,3,4]}[k])
    for q,a,b,m,w,ds in rows:
        ords=list(before[a][:4]);guard=before[a][4];observed=[]
        for p in range(a,m+1):
            o,qs=gate(p,ords);k=(o&48)//16
            if k:ords[k]+=1
            if o==129:guard+=1
            elif o==1:guard-=1
            if q not in qs:continue
            if p==m:break
            if guard or o not in (17,33) or qs[-1]!=q or q in qs[:-1]:raise ValueError('non-prefix source touch')
            observed.append(p)
        else:raise ValueError('no materialization touch')
        if tuple(observed)!=ds:raise ValueError('omitted source touch')
    # Map source operation edits to each KMB column before changing any bytes.
    edits=defaultdict(list);delta=[0,0,0,0]
    for p in sorted(set(drop)|set(ins)):
        o,qs=gate(p,before[p]);k=(o&48)//16;new=ins[p];removed=int(p in drop)
        edits[1].append((p,removed,[v for v,_ in new]));delta[0]+=len(new)-removed
        if removed and (o not in (17,33) or qs[-1]!=drop[p] or before[p][4]):raise ValueError('unsafe drop')
        for a,ckeys in ((1,[7]),(2,[5,6]),(3,[2,3,4])):
            vals=[v for new_o,v in new if (new_o&48)//16==a];d=int(removed and k==a);delta[a]+=len(vals)-d
            if vals or d:
                for j,col in enumerate(ckeys):edits[col].append((before[p][a],d,[v[j] for v in vals]))
    co=counts.copy();co[0]+=delta[0];co[1]+=delta[3];co[2]+=delta[2];co[3]+=delta[1]
    header=bytearray(h);struct.pack_into('<9Q',header,32,*co)
    def chunks(f,col):
        off,n=secs[col];size=1 if col==1 else 4;last=0
        for index,d,vals in edits.get(col,[]):
            end=index*size
            if end<last:raise ValueError('overlap in serialized edits')
            f.seek(off+last)
            while last<end:
                block=f.read(min(1<<22,end-last));yield block;last+=len(block)
            if vals:yield bytes(vals) if size==1 else struct.pack('<'+'I'*len(vals),*vals)
            last=end+d*size
        f.seek(off+last)
        while last<n:
            block=f.read(min(1<<22,n-last));yield block;last+=len(block)
    with open(src,'rb') as f,open(dst,'xb') as g:
        g.write(header)
        for reg in regs:g.write(struct.pack('<QQ',0,len(reg)));g.write(reg)
        for col,(off,n) in sorted(secs.items()):
            width=1 if col==1 else 4;size=n+width*sum(len(vals)-d for _,d,vals in edits.get(col,[]));g.write(struct.pack('<QQ',col,size))
            for chunk in chunks(f,col):g.write(chunk)
    _,nq2,nb2,nr2,co2,regs2,secs2=parse(dst)
    if (nq2,nb2,nr2,co2,regs2)!=(nq,nb,nr,co,regs):raise ValueError('header mismatch')
    with open(src,'rb') as f,open(dst,'rb') as g:
        for col,(off,n) in sorted(secs2.items()):
            g.seek(off);total=0
            for chunk in chunks(f,col):
                if g.read(len(chunk))!=chunk:raise ValueError('readback mismatch')
                total+=len(chunk)
            if total!=n:raise ValueError('column length')
    return {'status':'PASS_SOURCE_PREFIX_STRUCTURE_AND_SERIALIZED_READBACK','selected':len(rows),'removed':len(drop),'inserted':sum(map(len,ins.values())),'source_operations':counts[0],'candidate_operations':co[0],'qubits':nq,'costed_gate_count':co[1],'source_sha256':sha(src),'candidate_sha256':sha(dst),'nonquantum_columns_byte_identical':True,'official_verifier_run':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('candidate',type=Path);p.add_argument('receipt',type=Path);p.add_argument('--idle-checker',required=True,type=Path);p.add_argument('--geometry-checker',required=True,type=Path);p.add_argument('--workdir',required=True,type=Path);a=p.parse_args()
    if sha(a.source)!=SOURCE:raise ValueError('unpinned DQI source')
    a.workdir.mkdir(parents=True,exist_ok=True);lif=a.workdir/'scratch.tsv';proof=a.workdir/'geometry.tsv'
    # Generate both source certificates freshly: no user-supplied proof list is admitted.
    arena=subprocess.run([a.idle_checker,a.source,lif,a.workdir/'noop.tsv',a.workdir/'registered-idle.tsv'],check=True,capture_output=True,text=True)
    with proof.open('x') as out:
        checker=subprocess.run([a.geometry_checker,a.source,lif],stdout=out,stderr=subprocess.PIPE,check=True,text=True)
    rows=load_rows(proof,parse(a.source)[1]);chosen=select(rows,parse(a.source)[1]);result=compile_file(a.source,a.candidate,chosen)
    result.update({'source_checker':arena.stderr.strip(),'geometry_checker':checker.stderr.strip(),'proposals':len(rows),'proof_sha256':sha(proof),'geometry_checker_sha256':sha(a.geometry_checker),'idle_checker_sha256':sha(a.idle_checker)})
    a.receipt.write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)
