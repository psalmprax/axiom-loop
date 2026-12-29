"""Affine capacity obstruction for materialized block polynomial evaluations.
A finite sample gives a rigorous lower bound on GF(2) affine hull dimension:
if independent exact differences exist, no linear map from fewer bits can
produce these features on every head assignment. Not a lower bound for
nonlinear reconstruction or valid-syndrome-restricted heads.
"""
import json,random,argparse
from pathlib import Path
from axiom_r52_block_transfer import polynomial,trim,MASK

def vector(heads,L):
    pol=polynomial(heads)
    n=2*L+2;bits=0
    for j,p in enumerate(pol[:6]):
        assert len(trim(p))<=n
        for i,v in enumerate(p[:n]):
            assert 0<=v<=MASK;bits|=v<<(12*(j*n+i))
    return bits

def rank_step(basis,v):
    while v:
        k=v.bit_length()-1
        if k not in basis:basis[k]=v;return True
        v^=basis[k]
    return False

def run(seed,samples):
    rng=random.Random(seed);out=[]
    for L in range(1,8):
        def choose():return [(i,[rng.randrange(4096),rng.randrange(4096)],[rng.randrange(4096),rng.randrange(4096)])for i in range(2,2+L)]
        origin=vector(choose(),L);basis={};indices=[]
        for i in range(samples):
            x=vector(choose(),L)
            if rank_step(basis,x^origin):indices.append(i)
        cap=48*L+49
        out.append(dict(pairs=L,samples=samples,rank_lower_bound=len(basis),source_head_bits=48*L,nominal_source_plus_scratch_bits=cap,
            rank_excess=max(0,len(basis)-cap),independent_sample_indices=indices,affine_pack_impossible=len(basis)>cap))
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--seed',type=int,default=520408);p.add_argument('--samples',type=int,default=768);a=p.parse_args();r=run(a.seed,a.samples);Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print([{k:v for k,v in x.items()if k!='independent_sample_indices'}for x in r])
