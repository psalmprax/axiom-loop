"""Merge separately certified R39 event deletions and contiguous CX rewrites.

This is a lossless KMB column assembler, not a proof of the optimization.
Original event coordinates; disjoint edits only. Every retained column
segment is checked on readback. Registers and sections 10/11 stay exact.
"""
from pathlib import Path
import argparse, hashlib, json, struct
from collections import Counter
import numpy as np
from omega_r9_prune_clean import parse, sha

FIELDS={1:0,2:1,3:1,4:1,5:2,6:2,7:3,8:4,9:5}

def _mmap(path,off,n,k):
    dtype=np.dtype('u1' if k==1 else '<u4')
    if n%dtype.itemsize:raise ValueError('bad column alignment')
    return np.memmap(path,dtype=dtype,mode='r',offset=off,shape=(n//dtype.itemsize,)) if n else np.empty(0,dtype=dtype)

def _kind(o,k):
    if k==1:return np.ones(len(o),dtype=bool)
    if k in (2,3,4):return (o&48)==48
    if k in (5,6):return (o&48)==32
    if k==7:return (o&48)==16
    if k==8:return (o&64)!=0
    if k==9:return (o&128)!=0
    raise ValueError('unsupported column')

def splice(src,dst,delete_mask,drop_plan,cx_plan):
    h,counts,endreg,secs,nq=parse(src)
    if src.resolve()==dst.resolve() or dst.exists():raise ValueError('new output required')
    op=_mmap(src,*secs[1],1);n=len(op)
    if n!=counts[0]:raise ValueError('opcode count')
    dead=np.empty(0,dtype=np.int64)
    if delete_mask:
        m=np.memmap(delete_mask,dtype='u1',mode='r');
        if m.size!=n:raise ValueError('mask length')
        pieces=[]
        for a in range(0,n,1<<22):
            c=m[a:a+(1<<22)]
            if np.any(c>1):raise ValueError('nonbinary mask')
            z=np.flatnonzero(c)+a
            if np.any(~np.isin(op[z],[1,64,65,66,129,192,193,194])):raise ValueError('dead mask touches unsupported gate')
            pieces.append(z)
        dead=np.concatenate(pieces)
    drops=[]
    if drop_plan:
        for line in drop_plan.read_text().splitlines():
            if not line.strip():continue
            row=line.split();i=int(row[0]);code=int(row[2] if row[1]=='DROP' else row[1]);
            if not 0<=i<n or code not in (16,17,32,33,34,48,49,50) or op[i]!=code:raise ValueError('unsupported/mismatched gate deletion')
            drops.append(i)
    singles=np.array(sorted([*map(int,dead),*drops]),dtype=np.int64)
    if len(singles)>1 and np.any(np.diff(singles)<=0):raise ValueError('duplicate deletion')
    ranges=[];cxs=None
    if cx_plan:
        if cx_plan.suffix == '.lcx':
            with cx_plan.open('rb') as f:
                if f.read(4)!=b'LCX1':raise ValueError('LCX1 magic')
                windows=struct.unpack('<Q',f.read(8))[0]
                if not 0<windows<=n:raise ValueError('LCX1 window count')
                st=[];en=[];off=[0];parts=[]
                for _ in range(windows):
                    a,b,k=struct.unpack('<QQQ',f.read(24))
                    if not a<b<=n or k>=b-a:raise ValueError('LCX1 invalid window')
                    d=f.read(k*8)
                    if len(d)!=k*8:raise ValueError('LCX1 truncated payload')
                    st.append(a);en.append(b);off.append(off[-1]+k);parts.append(np.frombuffer(d,dtype='<u4').reshape(-1,2))
                if f.read(1):raise ValueError('LCX1 trailing data')
            starts=np.asarray(st,dtype=np.int64);ends=np.asarray(en,dtype=np.int64);offsets=np.asarray(off,dtype=np.int64);pairs=np.concatenate(parts,axis=0)
        else:
            with np.load(cx_plan,allow_pickle=False) as t:
                starts=np.asarray(t['starts'],dtype=np.int64);ends=np.asarray(t['ends'],dtype=np.int64);offsets=np.asarray(t['offsets'],dtype=np.int64);pairs=np.asarray(t['pairs'])
        if len(starts)!=len(ends) or len(offsets)!=len(starts)+1 or offsets[0]!=0 or offsets[-1]!=len(pairs) or pairs.ndim!=2 or pairs.shape[1]!=2:raise ValueError('CX plan shape')
        if np.any(offsets[1:]<offsets[:-1]) or not np.issubdtype(pairs.dtype,np.integer) or np.any(pairs<0) or np.any(pairs>=nq) or np.any(pairs[:,0]==pairs[:,1]):raise ValueError('CX operands/offsets')
        for i,(a,b) in enumerate(zip(starts,ends)):
            a,b=int(a),int(b)
            if not 0<=a<b<=n or np.any(op[a:b]!=33):raise ValueError('noncontiguous CX window')
            if ranges and a<ranges[-1][1]:raise ValueError('CX ranges overlap')
            if np.searchsorted(singles,a)!=np.searchsorted(singles,b):raise ValueError('overlap between deletion and CX window')
            p=pairs[offsets[i]:offsets[i+1]].astype('<u4',copy=False)
            if len(p)>=b-a:raise ValueError('nonimproving CX replacement')
            ranges.append((a,b,p))
    event_boundaries=np.array(sorted(set(singles.tolist()+[int(i) for i in singles+1]+[x for a,b,_ in ranges for x in (a,b)])),dtype=np.int64)
    # Map source operation boundaries to each consumed column's rank.
    ranks={k:np.empty(len(event_boundaries),dtype=np.int64) for k in FIELDS};tails={k:0 for k in FIELDS};j=0
    for a in range(0,n,1<<22):
        b=min(n,a+(1<<22));z=np.searchsorted(event_boundaries,b,side='right');c=op[a:b]
        if j<z:
            q=event_boundaries[j:z]-a
        for k in FIELDS:
            v=_kind(c,k)
            if j<z:
                pref=np.empty(len(c)+1,dtype=np.int64);pref[0]=0;np.cumsum(v,out=pref[1:]);ranks[k][j:z]=tails[k]+pref[q]
            tails[k]+=int(v.sum())
        j=z
    if j!=len(event_boundaries):raise ValueError('unmapped boundaries')
    for k,i in FIELDS.items():
        if tails[k]!=counts[i]:raise ValueError(f'header count mismatch {k}')
    idx={int(v):i for i,v in enumerate(event_boundaries)}
    edits={k:[] for k in FIELDS}
    for i in singles:
        a,b=idx[int(i)],idx[int(i+1)]
        for k in FIELDS:
            st,en=int(ranks[k][a]),int(ranks[k][b]);
            if en!=st:edits[k].append((st,en,b''))
    for a,b,p in ranges:
        x,y=idx[a],idx[b]
        for k in (1,5,6):
            st,en=int(ranks[k][x]),int(ranks[k][y]);
            if en-st!=b-a:raise ValueError('not full CX window in column')
            data=bytes([33])*len(p) if k==1 else p[:,k-5].astype('<u4').tobytes()
            edits[k].append((st,en,data))
    nc=counts[:];expected={}
    for k,es in edits.items():
        es.sort(key=lambda t:(t[0],t[1]));last=0;stride=1 if k==1 else 4;new=tails[k]
        for a,b,d in es:
            if not last<=a<b<=tails[k] or len(d)%stride:raise ValueError('overlapping/unaligned column patch')
            new+=len(d)//stride-(b-a);last=b
        expected[k]=new
        nc[FIELDS[k]]=new
    if len(set(expected[k] for k in (2,3,4)))!=1 or expected[5]!=expected[6]:raise ValueError('arity column mismatch')
    nh=bytearray(h);struct.pack_into('<9Q',nh,32,*nc)
    def chunks(k):
        off,nbytes=secs[k];stride=1 if k==1 else 4;col=_mmap(src,off,nbytes,k) if k in FIELDS else np.memmap(src,dtype='u1',mode='r',offset=off,shape=(nbytes,)) if nbytes else np.empty(0,dtype='u1')
        pos=0
        for a,b,d in edits.get(k,[]):
            for i in range(pos,a,1<<22):yield col[i:min(a,i+(1<<22))].tobytes()
            if d:yield d
            pos=b
        for i in range(pos,len(col),1<<22):yield col[i:i+(1<<22)].tobytes()
    with src.open('rb') as f,dst.open('xb') as g:
        g.write(nh);f.seek(104);reg=f.read(endreg-104);g.write(reg)
        for k,(off,nbytes) in sorted(secs.items(),key=lambda x:x[1][0]):
            want=expected[k]*(1 if k==1 else 4) if k in expected else nbytes
            g.write(struct.pack('<QQ',k,want));actual=0
            for block in chunks(k):g.write(block);actual+=len(block)
            if actual!=want:raise ValueError('emitted size')
    hh,cc,ee,ss,nn=parse(dst)
    if bytes(nh)!=hh or cc!=nc or ee!=endreg or nn!=nq:raise ValueError('candidate header')
    with dst.open('rb') as g:
        g.seek(104)
        if g.read(len(reg))!=reg:raise ValueError('register mismatch')
        for k,(off,nbytes) in ss.items():
            g.seek(off);actual=0
            for block in chunks(k):
                if g.read(len(block))!=block:raise ValueError(f'column {k} readback')
                actual+=len(block)
            if actual!=nbytes:raise ValueError('readback size')
    return {'scope':'column assembly and readback only; individual semantic proofs required','source_sha256':sha(src),'candidate_sha256':sha(dst),'allocated_qubits':nq,'source_counts':counts,'candidate_counts':nc,'dead_mask_deletions':int(len(dead)),'other_gate_deletions':len(drops),'cx_windows':len(ranges),'cx_saved':sum(b-a-len(p) for a,b,p in ranges),'register_metadata_exact':True,'unchanged_sections_10_11':True,'all_columns_read_back':True,'overlap_rejected':True}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('candidate',type=Path);p.add_argument('--dead-mask',type=Path);p.add_argument('--drops',type=Path);p.add_argument('--cx-plan',type=Path);p.add_argument('--receipt',type=Path);a=p.parse_args();r=splice(a.source,a.candidate,a.dead_mask,a.drops,a.cx_plan);s=json.dumps(r,indent=2)+'\n';print(s);a.receipt and a.receipt.write_text(s)
