"""Frozen synthetic field-completion fixtures, independent of all proposal routes."""
from __future__ import annotations
from pathlib import Path
import hashlib,json,random
P=Path(__file__).parent
POLY={12:4179,24:16777243}
DEV=("dev_sparse","dev_sym_pairs","dev_one_row","dev_two_rows","dev_column_cluster","dev_corrupt")
HOLD=("hold_block","hold_ladder","hold_bands","hold_checker","hold_no_anchor","hold_corrupt")
COUNT=20
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def mul(a,b,p):
    z=0;n=p.bit_length()-1
    while b:
        if b&1:z^=a
        b>>=1;a<<=1
        if a>>n:a^=p
    return z
def lin(cols,x):
    z=0
    for i,c in enumerate(cols):
        if x>>i&1:z^=c
    return z
def field(n,seed,shared,steps):
    rng=random.Random(seed)
    frames=[]
    for axis in range(3):
        v=[1<<i for i in range(n)]
        for _ in range(steps*n):
            a,b=rng.sample(range(n),2);v[a]^=v[b]
        frames.append(v)
    L,R,O=frames
    if shared:R=L[:]
    def truth(a,b):return lin(O,mul(lin(L,a),lin(R,b),POLY[n]))
    return truth,[[truth(1<<i,1<<j)for j in range(n)]for i in range(n)]
def mask_for(family,n,rng,k):
    allcells=[(i,j)for i in range(n)for j in range(n)]
    if family in ("dev_sparse","dev_corrupt","hold_corrupt"):
        return set(rng.sample(allcells,rng.randrange(1,n+1)))
    if family=="dev_sym_pairs":
        allowed=[(i,j)for i in range(1,n)for j in range(i+1,n)]
        pairs=rng.sample(allowed,rng.randrange(1,2*n))
        return set(pairs)|{(j,i)for i,j in pairs}
    if family in ("dev_one_row","dev_two_rows","hold_ladder"):
        keep=set(rng.sample(range(n),2 if family=="dev_two_rows" else 1))
        cols=rng.sample(range(n),min(n-1,4+k%max(1,n-5)))
        if family=="hold_ladder":
            # Distinct held-out topology: two adjacent ladder cells per row, with rotating direction.
            return {(i,cols[(i+k+d)%len(cols)])for i in range(n)if i not in keep for d in (0,1)}
        return {(i,rng.choice(cols))for i in range(n)if i not in keep}
    if family=="dev_column_cluster":
        cols=rng.sample(range(n),rng.randrange(2,min(6,n)))
        return {(i,j)for i in range(n)for j in cols if rng.random()<0.45}
    if family=="hold_block":
        a,b=rng.randrange(1,n-1),rng.randrange(1,n-1)
        rr=rng.sample(range(n),a);cc=rng.sample(range(n),b)
        return {(i,j)for i in rr for j in cc}
    if family=="hold_bands":
        keep=set(rng.sample(range(n),2));cc=set(rng.sample(range(n),n-2))
        return {(i,j)for i in range(n)if i not in keep for j in cc if (i+j+k)%3!=0}
    if family=="hold_checker":
        rr=rng.sample(range(n),n-3);cc=rng.sample(range(n),n-4)
        return {(i,j)for i in rr for j in cc if (i+j+k)%2==0}
    if family=="hold_no_anchor":
        return {(i,(i+k)%n)for i in range(n)}
    raise ValueError(family)
def make(split,family,k):
    fidx=(DEV if split=="development"else HOLD).index(family)
    seed=(920000 if split=="development"else 930000)+fidx*1000+k
    rng=random.Random(seed)
    n=12 if split=="development" or (family not in ("hold_checker","hold_corrupt") and k%2==0)else 24
    shared=(k%3==0)
    truth,T=field(n,seed+50000,shared,2+k%3 if split=="development" else 5+k%3)
    O=[r[:]for r in T]
    erased=mask_for(family,n,rng,k)
    for i,j in erased:O[i][j]=None
    corrupted=[]
    if family.endswith("corrupt"):
        good=[(i,j)for i in range(n)for j in range(n)if O[i][j]is not None]
        for i,j in rng.sample(good,1+k%2):
            O[i][j]^=rng.randrange(1,1<<n)
            corrupted.append([i,j])
    # Heldout operands are generated independently of the observed tensor masks.
    h=random.Random(seed+80000);pairs=[]
    for _ in range(8):
        a,b=h.randrange(1<<n),h.randrange(1<<n);pairs.append([a,b,truth(a,b)])
    return {"case_id":f"{split}-{family}-{k:02d}","family":family,"degree":n,
            "observed":O,"truth":T,"pairs":pairs,"erased":len(erased),"corrupted":corrupted}
def make_split(split):
    fam=DEV if split=="development"else HOLD
    return {"schema":"nexus-r2-field-completion-fixtures/1","split":split,"families":list(fam),
            "cases":[make(split,f,k)for f in fam for k in range(COUNT)]}
if __name__=="__main__":
    for split,name in (("development","development.json"),("structural_holdout","holdout.json")):
        d=make_split(split)
        raw=(json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
        P.joinpath(name).write_bytes(raw)
        print(name,len(d["cases"]),hashlib.sha256(raw).hexdigest())
