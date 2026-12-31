"""Prefix DAG of exact learned modulo-eight recoder contraction sequences.

Only byte-identical ordered operations are merged. Distinct algebraic
representations may have different stochastic outputs and are not equated.
Per-model cache is ephemeral, never shared across frozen weights.
"""
from itertools import product
import numpy as np
STYLES=("legacy","short","signed","binary")

def sequence(style,a,b):
    if style not in STYLES or type(a)is not int or type(b)is not int or not(0<=a<8 and 0<=b<8):
        raise ValueError("invalid recoder row")
    opts=[(a,b,False),(b,a,False)]
    if style=='legacy':u,v,neg=a,b,False
    elif style=='signed':
        opts.extend(((a,(8-b)%8,True),(b,(8-a)%8,True)))
        u,v,neg=min(opts,key=lambda x:(x[1]+int(x[2]),x[2],x[1],x[0]))
    elif style=='binary':
        def count(m):return 0 if m<2 else m.bit_length()-1+m.bit_count()-1
        u,v,neg=min(opts,key=lambda x:(count(x[1]),x[1],x[0]))
    else:u,v,neg=min(opts,key=lambda x:(x[1],x[0]))
    if style=='binary':
        if v==0:return 0,()
        steps=[]
        for digit in bin(v)[3:]:
            steps.append(("double",0))
            if digit=='1':steps.append(("add",u))
        return u,tuple(steps)
    return 0,tuple([("add",u)]*v+([("neg",0)] if neg else []))

def compile_mul_dag(k):
    if k.shape!=(6,8,8,8)or k.dtype!=np.float64 or not np.isfinite(k).all() or np.min(k)<0 or np.max(abs(k.sum(-1)-1))>2e-10:
        raise ValueError("invalid learned kernel")
    add=k[4];sub=k[5];I=np.eye(8);cache={};calls=0;baseline=0;hits=0;by={}
    def compute(start,steps):
        nonlocal calls,hits
        key=(start,steps)
        if key in cache:hits+=1;return cache[key]
        if not steps:p=I[start].copy()
        else:
            p=compute(start,steps[:-1]);op,u=steps[-1]
            if op=="add":p=p@add[:,u,:]
            elif op=="double":p=p@add[np.arange(8),np.arange(8),:]
            elif op=="neg":p=p@sub[0,:,:]
            else:raise RuntimeError("unsupported operation")
            calls+=1
        p.flags.writeable=False;cache[key]=p
        return p
    for style in STYLES:
        M=np.empty((8,8,8))
        for a,b in product(range(8),repeat=2):
            start,steps=sequence(style,a,b);baseline+=len(steps);M[a,b]=compute(start,steps)
        z=k.copy();z[0]=M;by[style]=z
    return by,{"baseline_probability_contractions":baseline,"dag_probability_contractions":calls,"cache_hits":hits,"unique_prefix_states":len(cache),
               "cache_payload_bytes":sum(x.nbytes for x in cache.values()),"output_entries":sum(z.size for z in by.values())}
