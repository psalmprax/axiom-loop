"""Find exact frame orbits under GF64 input multiplication and Frobenius.
The original six input basis bits are used. Target norm and inverse spaces
are checked under both generators, not assumed invariant.
"""
import argparse,json
from pathlib import Path
from axiom_r51_reassembly import combine,tt,power
from axiom_r51_rank_escape import solve_basis,reduce_coord
from axiom_r52_adjugate import polar,truth_pol

def gf(x,y):
    z=0
    while y:
        if y&1:z^=x
        y>>=1;x<<=1
        if x&64:x^=67
    return z
def canonical(v):
    B=solve_basis(v);out=[]
    for p,(x,_) in sorted(B.items()):
        for q,z in out:
            if x>>q&1:x^=z
        out.append((p,x))
    return tuple(x for p,x in reversed(out))
def permute(t,p):return sum(((t>>p[x])&1)<<x for x in range(64))
def transform_pol(v,p):
    return polar_map(v,p)
def polar_map(v,p):
    import itertools
    pairs=list(itertools.combinations(range(6),2))
    t=tt(lambda x:sum(((x>>i&1)&(x>>j&1))*(v>>k&1)for k,(i,j)in enumerate(pairs))%2)
    return truth_pol(permute(t,p))
def main(path,targetfile,out,reps):
    rows=[list(map(int,l.split()))for l in Path(path).read_text().splitlines()]
    words=[canonical([polar(*r[j:j+2])for j in range(0,16,2)])for r in rows]
    assert len(set(words))==len(words)==1120
    index={x:i for i,x in enumerate(words)}
    perms=[[gf(x,2)for x in range(64)],[gf(x,x)for x in range(64)]]
    norm=rows[0][-2:];target=list(map(int,Path(targetfile).read_text().split()))
    for p in perms:
        assert len(set(p))==64
        for space in (norm,target):
            B=solve_basis(space);assert all(not reduce_coord(permute(t,p),B)[0]for t in space)
    maps=[]
    for p in perms:
        trans=[polar_map(1<<j,p)for j in range(15)]
        maps.append([index[canonical([combine(trans,v)for v in c])]for c in words])
    remaining=set(range(len(rows)));orbits=[]
    while remaining:
        r=min(remaining);seen={r};queue=[r]
        for x in queue:
            for m in maps:
                y=m[x]
                if y not in seen:seen.add(y);queue.append(y)
        remaining-=seen;orbits.append(sorted(seen))
    Path(reps).write_text(''.join(' '.join(map(str,rows[x[0]]))+'\n'for x in orbits))
    result=dict(frames=len(rows),orbit_count=len(orbits),orbits=orbits,reps=[o[0]for o in orbits],sizes=[len(o)for o in orbits],verified_norm_inverse_invariance=True)
    Path(out).write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items()if k!='orbits'})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('frames');p.add_argument('targets');p.add_argument('out');p.add_argument('reps');a=p.parse_args();main(a.frames,a.targets,a.out,a.reps)
