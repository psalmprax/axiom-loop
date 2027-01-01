"""Fresh masked finite-field fixtures; no import of either discovery or verifier."""
from __future__ import annotations
import hashlib,json,random
from .learning_fixtures import field

DEV=("stair_columns","row_fan","diagonal_islands","wide_cross","ring_sparse","mixed_corrupt")
HOLD=("striped_columns","one_row_wedges","interlocking_rectangles","upper_lattice","cross_braid","blocked_corrupt","no_complete_row")
COUNT=16

def canon(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()+b"\n"

def mask(f,n,rng,k):
    rs=list(range(n));cs=list(range(n));rng.shuffle(rs);rng.shuffle(cs)
    if f=="stair_columns":
        keep=cs[:2+k%3];return {(rs[i],cs[len(keep)+(i+k)%(n-len(keep))]) for i in range(1,n)}
    if f=="row_fan":
        keep=rs[:2+k%3];return {(rs[i],cs[1+i%(n-1)]) for i in range(len(keep),n)}
    if f=="diagonal_islands":
        return {(rs[i],cs[i]) for i in range(1,n,2)}|{(rs[i],cs[(i+2)%n]) for i in range(1,n-2,3)}
    if f=="wide_cross":
        return {(r,c) for r in rs[2:] for c in cs[2:] if (r+c+k)%4==0}
    if f=="ring_sparse":
        return {(rs[i],cs[(i+1)%n]) for i in range(1,n-1)}
    if f=="mixed_corrupt":
        return {(rs[i],cs[(i+3)%n]) for i in range(2,n)}
    if f=="striped_columns":
        # Exactly one complete row; multiple complete columns, so transposed cyclic is admissible.
        return {(rs[i],cs[3+(2*i+k)%(n-3)]) for i in range(1,n)}|{(rs[i],cs[3+(2*i+k+1)%(n-3)]) for i in range(1,n) if i%2}
    if f=="one_row_wedges":
        return {(rs[i],cs[1+(i+j+k)%(n-1)]) for i in range(1,n) for j in range(1+i%3)}
    if f=="interlocking_rectangles":
        return {(r,c) for r in rs[2:n//2+2] for c in cs[2:n//2+1]}|{(r,c) for r in rs[n//2+2:] for c in cs[n//2+1:]}
    if f=="upper_lattice":
        return {(i,j) for i in range(1,n) for j in range(i+1,n) if (i*j+k)%3==0}
    if f=="cross_braid":
        return {(rs[i],cs[(i+k)%n]) for i in range(1,n-2)}|{(rs[i],cs[(i+k+3)%n]) for i in range(3,n-1)}
    if f=="blocked_corrupt":
        return {(r,c) for r in rs[2:n//2+2] for c in cs[2:n//2+2]}
    if f=="no_complete_row":
        return {(rs[i],cs[(i+k)%(n-2)]) for i in range(n)}
    raise ValueError(f)

def make_split(split):
    fam=DEV if split=="development" else HOLD
    cases=[]
    for fidx,f in enumerate(fam):
        for k in range(COUNT):
            seed=(4726100 if split=="development" else 5379200)+fidx*1000+k
            rng=random.Random(seed);n=12 if k%2==0 else 24
            shared=k%3==0
            truth,T=field(n,seed+50000,shared,7+(k%4))
            O=[r[:] for r in T]
            erased=mask(f,n,rng,k)
            for i,j in erased:O[i][j]=None
            corrupt=[]
            if f.endswith("corrupt"):
                good=[(i,j) for i in range(n) for j in range(n) if O[i][j] is not None]
                for i,j in rng.sample(good,1+k%2):
                    O[i][j]^=rng.randrange(1,1<<n);corrupt.append([i,j])
            pairs=[]
            h=random.Random(seed+80000)
            for _ in range(8):
                a,b=h.randrange(1<<n),h.randrange(1<<n);pairs.append([a,b,truth(a,b)])
            cases.append({"case_id":f"{split}-{f}-{k:02d}","family":f,"degree":n,
                          "observed":O,"truth":T,"pairs":pairs,"erased":len(erased),"corrupted":corrupt})
    return {"schema":"nexus-r3-field-dispatch-fixtures/1","split":split,"families":list(fam),"cases":cases}

if __name__=="__main__":
    for split in ("development","structural_holdout"):
        raw=canon(make_split(split));print(split,len(raw),hashlib.sha256(raw).hexdigest())
