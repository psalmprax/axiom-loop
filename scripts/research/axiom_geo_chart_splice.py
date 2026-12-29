"""Emit nonoverlapping exact verified field-chart windows into KMB columns.
Independently recheck source gate bytes and complete physical polynomial
identity before writing. Retain all classical/measurement columns verbatim;
read back the full replacement and unaffected byte ranges."""
from pathlib import Path
import argparse,json,struct
import numpy as np
from omega_r9_prune_clean import parse,sha
from axiom_geo_chart_schedule import read_ops,localize,independent_poly

def splice(source,dest,proof,literal):
    h,counts,regend,secs,nq=parse(source)
    if dest.exists()or dest.resolve()==source.resolve():raise ValueError("new candidate required")
    rows=sorted(proof['wins'],key=lambda x:x['start'])
    if not rows:raise ValueError("no verified windows")
    lit=read_ops(literal)
    op=np.memmap(source,dtype='u1',mode='r',offset=secs[1][0],shape=(counts[0],))
    bounds=np.array([p for r in rows for p in (r['start'],r['end'])],dtype=np.int64)
    if not np.all(np.diff(bounds)>=0)or bounds[0]<0 or bounds[-1]>len(op):raise ValueError("overlapping or invalid windows")
    masks={2:lambda x:(x&48)==48,5:lambda x:(x&48)==32,7:lambda x:(x&48)==16}
    ords={k:{}for k in masks};old={k:0 for k in masks};j=0
    for start in range(0,len(op),1<<22):
        stop=min(len(op),start+(1<<22));k=np.searchsorted(bounds,stop,side='left')
        chunk=op[start:stop]
        for c,fn in masks.items():
            m=fn(chunk)
            if k>j:
                pref=np.concatenate((np.zeros(1,dtype=np.int64),np.cumsum(m,dtype=np.int64)))
                for pos in bounds[j:k]:ords[c][int(pos)]=old[c]+int(pref[pos-start])
            old[c]+=int(m.sum())
        j=k
    if bounds[-1]==len(op):
        for c in masks:ords[c][len(op)]=old[c]
    events={k:[]for k in range(1,8)};old_t=new_t=old_ops=new_ops=0
    for r in rows:
        a,b=r['start'],r['end'];original=lit[a];replacement=[tuple(x)for x in r['ops']]
        if len(original)!=b-a or len(replacement)>=len(original):raise ValueError("cost criterion")
        if not np.array_equal(op[a:b],[x[0]for x in original]):raise ValueError("source opcode mismatch")
        if any(o[0]not in (17,33,34,49)or len(o)!=(o[0]&48)//16+1 for o in original+replacement):raise ValueError("unsupported operation")
        if any(q<0 or q>=nq for o in replacement for q in o[1:]):raise ValueError("wire range")
        allq=sorted({q for e in original+replacement for q in e[1:]})
        if independent_poly(localize(original,allq),len(allq))!=independent_poly(localize(replacement,allq),len(allq)):raise ValueError("polynomial mismatch")
        def columns(ops):
            v={k:[]for k in range(1,8)}
            for o,*q in ops:
                v[1].append(o);start={1:7,2:5,3:2}[len(q)]
                for i,w in enumerate(q):v[start+i].append(w)
            return v
        v0,v1=columns(original),columns(replacement)
        for k in range(1,8):
            c=2 if k in (2,3,4)else 5 if k in (5,6)else k
            start=a if k==1 else ords[c][a];stop=b if k==1 else ords[c][b]
            if stop-start!=len(v0[k]):raise ValueError("operand count")
            if k>1:
                raw=np.memmap(source,dtype='<u4',mode='r',offset=secs[k][0]+4*start,shape=(stop-start,)) if stop>start else []
                if list(raw)!=v0[k]:raise ValueError("source operand mismatch")
            events[k].append((start,stop,v1[k]))
        ot=sum(e[0]==49 for e in original);nt=sum(e[0]==49 for e in replacement)
        if nt>ot:raise ValueError("Toffoli increase")
        old_t+=ot;new_t+=nt;old_ops+=len(original);new_ops+=len(replacement)
    delta={k:sum(len(v)-(b-a)for a,b,v in x)for k,x in events.items()}
    newcounts=counts[:]
    for j,k in enumerate((1,2,5,7)):newcounts[j]+=delta[k]
    header=bytearray(h);struct.pack_into('<9Q',header,32,*newcounts)
    def stream(k):
        offset,n=secs[k];size=1 if k==1 else 4
        with open(source,'rb')as f:
            def copy(a,b):
                f.seek(offset+size*a);left=size*(b-a)
                while left:
                    z=f.read(min(4<<20,left))
                    if not z:raise ValueError("truncation")
                    left-=len(z);yield z
            pos=0
            for a,b,v in events.get(k,[]):
                if a<pos:raise ValueError("operand overlap")
                yield from copy(pos,a)
                yield bytes(v)if k==1 else struct.pack('<'+'I'*len(v),*v)
                pos=b
            yield from copy(pos,n//size)
    with open(source,'rb')as f,open(dest,'xb')as g:
        g.write(header);f.seek(104);g.write(f.read(regend-104))
        for k,(off,n) in sorted(secs.items()):
            size=1 if k==1 else 4;newn=n+size*delta.get(k,0)
            g.write(struct.pack('<QQ',k,newn));w=0
            for block in stream(k):g.write(block);w+=len(block)
            if w!=newn:raise AssertionError("section size")
    nh,nc,ne,ns,nq2=parse(dest)
    if nh!=header or nc!=newcounts or nq2!=nq or ne!=regend:raise AssertionError("header mismatch")
    with open(source,'rb')as f,open(dest,'rb')as g:
        f.seek(104);g.seek(104)
        if f.read(regend-104)!=g.read(regend-104):raise AssertionError("register")
        for k in sorted(ns):
            g.seek(ns[k][0]);w=0
            for block in stream(k):
                if g.read(len(block))!=block:raise AssertionError("readback")
                w+=len(block)
            if w!=ns[k][1]:raise AssertionError("readback size")
    return dict(source_sha256=sha(source),candidate_sha256=sha(dest),qubits=nq,windows=len(rows),source_ops=counts[0],candidate_ops=newcounts[0],saved_ops=old_ops-new_ops,removed_t=old_t-new_t,exact_polynomial_and_readback=True,classical_columns_unchanged=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('candidate',type=Path);p.add_argument('proof',type=Path);p.add_argument('literal',type=Path);p.add_argument('receipt',type=Path);a=p.parse_args()
    r=splice(a.source,a.candidate,json.loads(a.proof.read_text()),a.literal);a.receipt.write_text(json.dumps(r,indent=2)+'\n');print(r)
