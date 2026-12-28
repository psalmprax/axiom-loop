"""Balanced actual-circuit slices, compared directly with official Kickmix.
Each independent slice starts with zero dependency depths; these tests check
real opcode patterns, not the whole-circuit prefix state or competition score.
"""
import argparse
import hashlib
import json
import struct
import subprocess
import tempfile
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
def parse(src):
    size=src.stat().st_size
    with src.open('rb') as f:
        h=f.read(104); version,nq,nb,nr,*counts=struct.unpack_from('<4I9Q',h,16)
        assert version==2 and counts[7:]==[0,0]
        for _ in range(nr):
            k,n=struct.unpack('<QQ',f.read(16));assert k==0;f.seek(n,1)
        endreg=f.tell();sec={}
        while f.tell()<size:
            k,n=struct.unpack('<QQ',f.read(16));assert 1<=k<=11 and k not in sec
            sec[k]=(f.tell(),n);f.seek(n,1)
        assert set(sec)==set(range(1,12)) and f.tell()==size
    return h,counts,endreg,sec
def count(a):
    x=a&48
    return np.array([len(a),np.count_nonzero(x==48),np.count_nonzero(x==32),np.count_nonzero(x==16),
        np.count_nonzero(a&64),np.count_nonzero(a&128),np.count_nonzero((a&127)==19)],dtype=np.int64)
def boundaries(src,sec,thresholds):
    op=np.memmap(src,dtype='u1',mode='r',offset=sec[1][0],shape=(sec[1][1],))
    found={0:(0,np.zeros(7,dtype=np.int64))}; targets=iter(thresholds[1:]); target=next(targets,None)
    nesting=0; prior=np.zeros(7,dtype=np.int64)
    for start in range(0,len(op),1<<20):
        if target is None:break
        a=op[start:start+(1<<20)]
        levels=nesting+np.cumsum((a==129).astype('i4')-(a==1),dtype=np.int64)
        if levels.min()<0:raise ValueError('bad nesting')
        while target is not None and target<=start+len(a):
            first=max(0,target-start-1)
            i=np.flatnonzero(levels[first:]==0)
            if not len(i):break
            stop=first+int(i[0])+1
            found[target]=(start+stop,prior+count(a[:stop]));target=next(targets,None)
        nesting=int(levels[-1]);prior+=count(a)
    if target is not None:raise ValueError('unable to find balanced boundaries')
    return found
def emit(src,dst,h,endreg,sec,l,r):
    i,a=l;j,b=r;n=b-a
    assert j>i and n[0]==j-i
    head=bytearray(h);struct.pack_into('<9Q',head,32,*map(int,n),0,0)
    # Slices have independent dependency state and no register declarations.
    # The binary reader requires dimensions exactly one plus max referenced id.
    def max_col(k,m):
        if not n[m]:return -1
        data=np.memmap(src,dtype='<u4',mode='r',offset=sec[k][0]+int(a[m])*4,shape=(int(n[m]),))
        return int(data.max())
    nq=1+max(max_col(k,m) for k,m in [(2,1),(3,1),(4,1),(5,2),(6,2),(7,3)])
    nb=1+max(max_col(k,m) for k,m in [(8,4),(9,5)])
    struct.pack_into('<3I',head,20,nq,nb,0)
    # Quanta per column and matching count index.
    cs=[(0,1),(1,4),(1,4),(1,4),(2,4),(2,4),(3,4),(4,4),(5,4),(6,16)]
    with src.open('rb') as f,dst.open('wb') as g:
        g.write(head)
        for k,(m,z) in enumerate(cs,1):
            length=int(n[m])*z;g.write(struct.pack('<QQ',k,length))
            f.seek(sec[k][0]+int(a[m])*z)
            left=length
            while left:
                d=f.read(min(65536,left));assert d;left-=len(d);g.write(d)
        g.write(struct.pack('<QQQ',11,8,0))
def main():
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('official',type=Path);p.add_argument('evaluator',type=Path);a=p.parse_args()
    h,c,endreg,sec=parse(a.source)
    windows=[(0,1_000_000),(40_000_000,41_000_000),(112_000_000,113_000_000),(168_000_000,169_000_000),(169_900_000,170_000_000)]
    thresholds=sorted(set(x for row in windows for x in row));found=boundaries(a.source,sec,thresholds)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        dst=Path(tmp)/'slice.kmb'
        for l,r in windows:
            before,after=found[l],found[r];emit(a.source,dst,h,endreg,sec,before,after)
            import os
            env=dict(os.environ);env['PYTHONPATH']=str(a.official.resolve())
            script='import kickmix as km,sys,json; c=km.Circuit.from_file(sys.argv[1],format="kmb"); print(json.dumps({"instructions":len(c),"depth":c.reaction_depth()}))'
            ref=json.loads(subprocess.check_output(['/usr/bin/python3.13','-B','-c',script,str(dst)],env=env))
            ours=json.loads(subprocess.check_output([a.evaluator.resolve(),dst]))
            assert ref['instructions']==ours['instructions'] and ref['depth']==ours['reaction_depth'],(ref,ours)
            row={'start':before[0],'end':after[0],'slice_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'depth':ref['depth'],'instructions':ref['instructions'],'nested_guard_depth':ours['max_guard_depth']}
            rows.append(row);print(json.dumps(row),flush=True)
    print(json.dumps({'status':'all actual slice depths matched','rows':rows,'operations':sum(r['instructions'] for r in rows)}))
if __name__=='__main__':main()
