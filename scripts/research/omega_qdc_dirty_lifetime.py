"""Conservative signed-monomial dirty-lifetime proof on actual KMB bytes.
Boundary values and existing classical guard stack are arbitrary symbols.
Oversized common polynomial expressions are interned opaquely: equality may
be missed, never fabricated. Measurement on any changed value fails closed.
A passing lifetime proves a *single* dirty substitution conditional on its
original clean-start/end contract; no global mapping is inferred.
"""
import argparse,json
from collections import Counter
from pathlib import Path
import numpy as np
from omega_r9_prune_clean import parse,sha

ZERO=frozenset();ONE=frozenset({0})
class Algebra:
    def __init__(self,cap=64):self.next=0;self.opaque={};self.cap=cap
    def atom(self):
        x=frozenset({1<<self.next});self.next+=1;return x
    def hide(self,op,a,b):
        k=(op,frozenset((a,b)))
        if k not in self.opaque:self.opaque[k]=self.atom()
        return self.opaque[k]
    def xor(self,a,b):
        c=a^b
        return c if len(c)<=self.cap else self.hide('xor',a,b)
    def mul(self,a,b):
        if not a or not b:return ZERO
        if a==ONE:return b
        if b==ONE or a==b:return a
        if len(a)*len(b)>4*self.cap:return self.hide('mul',a,b)
        c=set()
        for x in a:
            for y in b:
                z=x|y
                if z in c:c.remove(z)
                else:c.add(z)
        return frozenset(c) if len(c)<=self.cap else self.hide('mul',a,b)

def check_lifetime(events,scratch,depth,cap=64):
    alg=Algebra(cap);xor,mul=alg.xor,alg.mul;dirty=alg.atom();vals={};bits={};states=[{},{}];ph=[ZERO,ZERO]
    guards=[ONE]+[alg.atom() for _ in range(depth)]
    def val(side,q):
        if q==scratch:return states[side].setdefault(q,dirty if side else ZERO)
        if q not in vals:vals[q]=alg.atom()
        return states[side].setdefault(q,vals[q])
    def bit(i):
        if i not in bits:bits[i]=alg.atom()
        return bits[i]
    def product(*vs):
        p=ONE
        for v in vs:p=mul(p,v)
        return p
    for k,(o,qs,b,c) in enumerate(events):
        base=o&127;guard=mul(guards[-1],bit(c)) if o&128 else guards[-1]
        if o==129:guards.append(guard);continue
        if o==1:
            if len(guards)==1:return {'status':'UNSUPPORTED_GUARD','event':k}
            guards.pop();continue
        if base not in (0,16,17,32,33,34,48,49,50,64,65,66,80):return {'status':'UNSUPPORTED_OPCODE','event':k,'opcode':o}
        if base==80:
            q=qs[0]
            if val(0,q)!=val(1,q):return {'status':'MEASUREMENT_EQUALITY_NOT_PROVED','event':k,'measurement_wire':q,'opaque':len(alg.opaque)}
            v=val(0,q);new=xor(v,mul(guard,v));states[0][q]=states[1][q]=new
            old=bit(b);bits[b]=xor(old,mul(guard,xor(old,alg.atom())));continue
        if base in (64,65,66):
            old=bit(b);delta=old if base==64 else xor(old,ONE) if base==65 else ONE
            bits[b]=xor(old,mul(guard,delta));continue
        for side in (0,1):
            v=[val(side,q) for q in qs];s=states[side]
            def toggle(q,delta):s[q]=xor(val(side,q),mul(guard,delta))
            if base==17:toggle(qs[0],ONE)
            elif base==33:toggle(qs[1],v[0])
            elif base==49:toggle(qs[2],mul(v[0],v[1]))
            elif base==34:
                d=xor(v[0],v[1]);toggle(qs[0],d);toggle(qs[1],d)
            elif base==50:
                d=mul(v[0],xor(v[1],v[2]));toggle(qs[1],d);toggle(qs[2],d)
            elif base in (16,32,48):ph[side]=xor(ph[side],product(guard,*v))
    mismatches=[q for q in states[0].keys()|states[1].keys() if xor(val(0,q),val(1,q))!=(dirty if q==scratch else ZERO)]
    ok=not mismatches and ph[0]==ph[1]
    return {'status':'PROVED_DIRTY_SUBSTITUTION' if ok else 'NOT_PROVED','mismatched_wires':sorted(mismatches),'phase_equal':ph[0]==ph[1],'opaque':len(alg.opaque)}

def window(path,lo,hi):
    _,counts,_,secs,_=parse(path)
    ds={k:np.memmap(path,mode='r',dtype='u1' if k==1 else '<u4',offset=secs[k][0],shape=(secs[k][1]//(1 if k==1 else 4),)) for k in range(1,10)}
    at=[0]*4;bc=cc=depth=0
    for i in range(0,lo,1<<22):
        a=ds[1][i:min(lo,i+(1<<22))]
        for j in (1,2,3):at[j]+=int(np.count_nonzero((a&48)==16*j))
        bc+=int(np.count_nonzero(a&64));cc+=int(np.count_nonzero(a&128));depth+=int(np.count_nonzero(a==129))-int(np.count_nonzero(a==1))
    events=[];depths=[]
    for i in range(lo,hi):
        o=int(ds[1][i]);n=(o&48)//16;qs=tuple(int(ds[k][at[n]]) for k in {0:(),1:(7,),2:(5,6),3:(2,3,4)}[n]);at[n]+=1
        b=int(ds[8][bc]) if o&64 else None;c=int(ds[9][cc]) if o&128 else None;bc+=bool(o&64);cc+=bool(o&128)
        depths.append(depth);events.append((o,qs,b,c));depth+=int(o==129)-int(o==1)
    return events,depths

def study(path,intervals,peak):
    rows=[(q,a,b) for q,a,b,end in intervals if end=='ZERO' and a<=peak<b]
    if not rows or len({q for q,_,_ in rows})!=len(rows):raise ValueError('zero-ending peak lifetimes')
    lo=min(a for q,a,b in rows);hi=max(b for q,a,b in rows);events,depths=window(path,lo,hi);result=[]
    for q,a,b in rows:
        proof=check_lifetime(events[a-lo:b-lo],q,depths[a-lo]);result.append({'scratch_wire':q,'start':a,'end':b,**proof})
    return {'schema':'axiom.qdc.dirty-lifetime-screen/v1','source_sha256':sha(path),'peak':peak,'source_scope':[lo,hi],'tested':len(rows),'proved':sum(r['status']=='PROVED_DIRTY_SUBSTITUTION' for r in result),'status_counts':dict(Counter(r['status'] for r in result)),'rows':result,'global_width_reduction':False}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('lifetimes',type=Path);p.add_argument('peak',type=int);p.add_argument('out',type=Path);a=p.parse_args()
    r=study(a.source,[(int(q),int(l),int(h),t) for q,l,h,t in map(str.split,a.lifetimes.read_text().splitlines())],a.peak);r['lifetimes_sha256']=sha(a.lifetimes);a.out.write_text(json.dumps(r,indent=2)+'\n');print(r['status_counts'])
