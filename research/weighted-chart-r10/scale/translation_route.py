"""Weighted additive chart x->x+b, e->ex/(x+b), excluding support at x=b.
Moments transform linearly without missing S0; undo is same chart in char2.
Host-only selection on exact syndrome locator and all-order predicate.
"""
from pathlib import Path
import sys,time,json,random,hashlib
import numpy as np
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'shtuka-r7/decoder'),str(ROOT/'shtuka-r6-transfer/decoder')]
from chart_admission import generate,moments,locator_from_s,true_locator,chart_status,phase,ANTI,LOG,Q,M,mul,inv,psq,evalp,native
from scale_route import act_s,act_d,action_word,action_mask,sha
R=Path(__file__).resolve().parent
SHIFTS=tuple(1<<j for j in range(12))
def sshift(s,b):
    # Lucas odd binomial entries via tensor Boolean lattice transform.
    # For index i=(k-1), update each high-bit destination from corresponding low index.
    a=list(s)
    for t in range(7):
        bit=1<<t;coef=psq(b,t)
        for i in range(len(a)):
            if i&bit:a[i]^=mul(coef,a[i^bit])
    return a
def dshift(D,b):
    # Polynomial composition D(z+b), same transform but transposed direction.
    a=list(D)
    for t in range((len(a)-1).bit_length()):
        bit=1<<t;coef=psq(b,t)
        for i in range(len(a)):
            if i&bit:a[i^bit]^=mul(coef,a[i])
    return a
def wordshift(e,b):
    out={}
    for j,v in e.items():
        x=ANTI[j];y=x^b
        if not y:raise ValueError('zero root prohibited')
        out[LOG[y]]=mul(v,mul(x,inv(y)))
    return out
cache={}
def maskshift(mask,b):
    if b not in cache:
        x=np.array(ANTI,np.int64);y=x^b;bad=y==0
        y[bad]=b
        dest=np.array([LOG[int(z)]for z in y],np.int64)
        # For x=b (absent support), define placeholder identity at j=b.
        im=np.array([mul(int(z),inv(int(w)))for z,w in zip(y,x)],np.int64)
        cols=np.array([[mul(int(z),1<<k)for k in range(12)]for z in im],np.int64)
        assert np.array_equal(np.sort(dest),np.arange(M))
        cache[b]=(dest,cols)
    dest,cols=cache[b]
    bits=(np.bitwise_count(mask[:,None]&cols)&1).astype(np.int64)
    t=np.sum(bits<<np.arange(12),axis=1)
    out=np.empty_like(mask);out[dest]=t
    return out
def choose(s,D):
    w=len(D)-1;stats=Counter()
    if w<34:return dict(initial='low_weight_unchanged',frob=None,shift=None,counts={},found=[False,False])
    initial=chart_status(s,D)['code'];stats['status']+=1
    if initial=='regular':return dict(initial=initial,frob=(0,0),shift=(0,0),counts=dict(stats),found=[True,True])
    f=None
    for t in range(1,12):
        stats['status']+=1
        if chart_status(act_s(s,t,0),act_d(D,t,0))['code']=='regular':f=(t,0);break
    if f is not None:return dict(initial=initial,frob=f,shift=f,counts=dict(stats),found=[True,True])
    for b in SHIFTS:
        if evalp(D,b)==0:stats['support_zero_refusal']+=1;continue
        ss=sshift(s,b);dd=dshift(D,b)
        assert sshift(ss,b)==list(s) and dshift(dd,b)==list(D)
        stats['status']+=1
        if chart_status(ss,dd)['code']=='regular':
            return dict(initial=initial,frob=None,shift=(0,b),counts=dict(stats),found=[False,True])
        for t in range(1,12):
            stats['status']+=1
            if chart_status(act_s(ss,t,0),act_d(dd,t,0))['code']=='regular':
                return dict(initial=initial,frob=None,shift=(t,b),counts=dict(stats),found=[False,True])
    return dict(initial=initial,frob=None,shift=None,counts=dict(stats),found=[False,False])
def transform(e,s,D,m,route):
    if route is None:return e,s,D,m
    t,b=route
    if b:
        e=wordshift(e,b);s=sshift(s,b);D=dshift(D,b);m=maskshift(m,b)
    if t:
        e=action_word(e,t,0);s=act_s(s,t,0);D=act_d(D,t,0);m=action_mask(m,t,0)
    return e,s,D,m
def build(seed,mask_seed):
    words=generate(seed);rg=np.random.default_rng(mask_seed)
    modes=('direct','frob','shift');S={k:[]for k in modes};Masks={k:[]for k in modes};E=[];decisions=[];meta=[];stats=Counter()
    for wi,(family,e0)in enumerate(words):
      for t0 in (0,int(rg.integers(1,12))):
        e=action_word(e0,t0,0);s=moments(e);D=locator_from_s(s);assert D==true_locator(e)
        route=choose(s,D);decisions.append(dict(word=wi,view=t0,family=family,weight=len(e),route=route))
        stats['views']+=1
        if len(e)>=34:
            stats['high_views']+=1;stats['initial_nonregular']+=route['initial']!='regular'
            stats['frob_found']+=route['found'][0];stats['shift_found']+=route['found'][1];stats['shift_extra_found']+=route['found'][1] and not route['found'][0]
            stats.update(route['counts'])
        for maskkind in ('random','single'):
            m=rg.integers(0,Q,M,dtype=np.int64)if maskkind=='random'else np.zeros(M,np.int64)
            if maskkind=='single'and e:
                j=next(iter(e));m[j]=e[j]&-e[j]
            expected=phase(e,m);E.append(expected);meta.append(dict(word=wi,view=t0,family=family,weight=len(e),mask=maskkind))
            for k in modes:
                rr=None if k=='direct'else route[k]
                ee,ss,dd,mm=transform(e,s,D,m,rr)
                assert moments(ee)==ss and true_locator(ee)==dd and phase(ee,mm)==expected
                if rr is not None:assert chart_status(ss,dd)['code']=='regular'
                if rr is not None and rr[1]:assert np.array_equal(maskshift(maskshift(m,rr[1]),rr[1]),m)
                S[k].append(ss);Masks[k].append(mm)
    S={k:np.asarray(v,np.int64)for k,v in S.items()};Masks={k:np.asarray(v,np.int64)for k,v in Masks.items()};E=np.asarray(E,bool);h=hashlib.sha256()
    for k in modes:h.update(S[k].tobytes());h.update(Masks[k].tobytes())
    h.update(E.tobytes());return S,Masks,E,decisions,meta,dict(stats),h.hexdigest()
def main():
    S,Masks,E,decisions,meta,stats,digest=build(10061011,10061012)
    print('pre-native translation guard',stats,digest,flush=True)
    (R/'translation-panel.json').write_text(json.dumps(dict(seed=10061011,mask_seed=10061012,shifts=SHIFTS,data_sha256=digest,guard_stats=stats,decisions=decisions,meta=meta),separators=(',',':'))+'\n')
    raw=ROOT/'shtuka-r8/decoder-input/r13.kmb';out=dict(raw_sha256=sha(raw),data_sha256=digest,guard_stats=stats,lanes=len(E),results=[])
    for seed in (10061013,10061015):
        base=None
        for k in S:
            r=native(raw,S[k],Masks[k],E,np.arange(len(E)),seed)
            if k=='direct':base=set(r['failing_rows'])
            fail=set(r['failing_rows']);r.update(mode=k,seed=seed,new_failures=len(fail-base),fixed_failures=len(base-fail))
            out['results'].append(r);print(k,seed,'union',r['union'],'value',r['value_errors'],'phase',r['raw_phase_errors'],'new/fixed',r['new_failures'],r['fixed_failures'],flush=True)
            (R/'translation-receipt.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
