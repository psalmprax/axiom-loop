import hashlib
from itertools import product
import struct
import sys
from pathlib import Path
import pytest
import numpy as np


def _fixture(path, events, width=4, bits=4):
    op=[];cols={i:[] for i in range(2,12)}
    for o,qs,b,c in events:
        op.append(o)
        for k,q in zip({0:(),1:(7,),2:(5,6),3:(2,3,4)}[len(qs)],qs):cols[k].append(q)
        if b is not None:cols[8].append(b)
        if c is not None:cols[9].append(c)
    payload={1:bytes(op)}|{k:np.array(v,dtype='<u4').tobytes() for k,v in cols.items()}
    header=b'\0'*16+struct.pack('<4I9Q',2,width,bits,0,len(op),len(cols[2]),len(cols[5]),len(cols[7]),len(cols[8]),len(cols[9]),0,0,0)
    with path.open('wb') as f:
        f.write(header)
        for k,raw in payload.items():f.write(struct.pack('<QQ',k,len(raw)));f.write(raw)


def _decode(c):
    at=[0]*4;b=cnd=0;events=[]
    for op_ in c.array[1]:
        o=int(op_);ar=(o&48)//16
        qs=tuple(int(c.array[k][at[ar]]) for k in {0:(),1:(7,),2:(5,6),3:(2,3,4)}[ar]);at[ar]+=1
        bit=int(c.array[8][b]) if o&64 else None;cond=int(c.array[9][cnd]) if o&128 else None;b+=bool(o&64);cnd+=bool(o&128)
        events.append((o,qs,bit,cond))
    return events


def _evaluate(events,x,bits,outcomes,ids):
    # Independent exhaustive basis-column signed branch evaluation. Outcome
    # coupling keyed by original source HMR identity, even after reordering.
    val=list(x);bits=list(bits);phase=0;guard=[1];measurements=[]
    for event_id,(o,qs,b,c) in zip(ids,events):
        base=o&127;active=guard[-1] & (bits[c] if c is not None else 1)
        if o==129:guard.append(active);continue
        if o==1:guard.pop();continue
        if not active:continue
        if base==80:
            y=outcomes[event_id];phase^=val[qs[0]]&y;val[qs[0]]=0;bits[b]=y;measurements.append(event_id)
        elif base in (17,33,49):
            v=1
            for q in qs[:-1]:v&=val[q]
            val[qs[-1]]^=v
        elif base in (0,16,32,48):
            v=1
            for q in qs:v&=val[q]
            phase^=v
        elif base in (64,65,66):bits[b]=0 if base==64 else 1 if base==65 else bits[b]^1
        else:raise ValueError('unsupported fixture operation')
    assert len(guard)==1
    return val,bits,phase,sorted(measurements)


def _imports(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/'scripts/research'))
    import axiom_ir_r4_hmr as m
    return m


def test_exact_column_emit_and_branch_identity(tmp_path,monkeypatch):
    m=_imports(monkeypatch)
    events=[(17,(0,),None,None),(33,(0,1),None,None),
            (129,(),None,1),(17,(2,),None,None),(1,(),None,None),
            (80,(2,),2,None),(80,(0,),0,None),(160,(1,2),None,0)]
    src=tmp_path/'source.kmb';dst=tmp_path/'candidate.kmb';_fixture(src,events)
    cols=m.Columns(src,block=3)
    plan,offsets=m.admit(cols,[(0,0,7,'HMR')],[(6,2,0,0)])
    assert plan==[(6,2,0,0)]
    assert m.emit(cols,plan,offsets,dst)==hashlib.sha256(dst.read_bytes()).hexdigest()
    ids=[0,1,6,2,3,4,5,7];candidate=_decode(m.Columns(dst,block=2))
    assert candidate==[events[i] for i in ids]
    for x,b,ys in product(product(range(2),repeat=4),product(range(2),repeat=4),product(range(2),repeat=2)):
        outcomes=dict(zip((5,6),ys))
        assert _evaluate(events,x,b,outcomes,list(range(len(events))))==_evaluate(candidate,x,b,outcomes,ids)
    for bad in [(6,1,0,0),(6,3,0,0),(6,2,1,0),(6,2,0,1)]:
        with pytest.raises(ValueError):cols.prove(*bad)
    with pytest.raises(ValueError):m.admit(cols,[(0,0,7,'HMR')],plan+plan)
    with pytest.raises(ValueError):m.emit(cols,plan,offsets,dst)


def test_guard_and_bit_hazards(tmp_path,monkeypatch):
    m=_imports(monkeypatch)
    events=[(17,(0,),None,None),(129,(),None,0),(17,(1,),None,None),(1,(),None,None),
            (66,(),0,None),(80,(0,),0,None)]
    src=tmp_path/'source.kmb';_fixture(src,events)
    c=m.Columns(src)
    for dest in (1,2,3,4):
        with pytest.raises(ValueError):c.prove(5,dest,0,0)
    with pytest.raises(ValueError):c.prove(5,5,0,0)


def test_stable_insert_order_in_sparse_columns():
    import numpy as np
    from collections import defaultdict
    # Destinations can have identical sparse-column ordinals while source
    # event boundaries differ; actual destination event order is required.
    mpath=Path(__file__).resolve().parents[1]/'scripts/research'
    sys.path.insert(0,str(mpath))
    try:
        from axiom_ir_r4_hmr import chunks
        a=np.array([9,10,11,12],dtype='<u4'); edits=defaultdict(list,{0:[(8,15,12),(7,20,11)]})
        out=np.frombuffer(b''.join(chunks(a,edits,{2,3})),dtype='<u4').tolist()
        assert out==[11,12,9,10]
    finally:sys.path.remove(str(mpath))


def test_full_region_fingerprint_detects_untouched_middle_change(tmp_path,monkeypatch):
    m=_imports(monkeypatch)
    from axiom_ir_r4_motifs import fingerprints
    base=[(33,(0,2),None,None),(17,(1,),None,None),(160,(2,1),None,0),(80,(2,),1,None)]
    rename=[(33,(1,3),None,None),(17,(0,),None,None),(160,(3,0),None,2),(80,(3,),3,None)]
    modified=list(rename);modified[1]=(16,(0,),None,None)
    results=[]
    for i,events,target in ((0,base,2),(1,rename,3),(2,modified,3)):
        p=tmp_path/f'{i}.kmb';_fixture(p,events)
        results.append(fingerprints(m.Columns(p),0,len(events),target,fixed=2))
    assert results[0]['full']==results[1]['full'] and results[0]['touch']==results[1]['touch']
    assert results[2]['touch']==results[0]['touch'] and results[2]['full']!=results[0]['full']
