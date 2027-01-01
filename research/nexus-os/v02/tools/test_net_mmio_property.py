#!/usr/bin/env python3
"""Independent randomized exact interval/PAT oracle for actual C policy."""
import ctypes as C,json,random
from pathlib import Path
import sys
lib=C.CDLL(str(Path(sys.argv[1]).resolve()))
verify=lib.verify_policy
u=C.c_uint64
verify.argtypes=[u,u,C.c_void_p,u,u,u,u];verify.restype=C.c_int
pat=lib.verify_pat
pat.argtypes=[u,C.POINTER(u)];pat.restype=C.c_int
class D(C.Structure):
    _fields_=[('type',C.c_uint32),('pad',C.c_uint32),('base',u),('virtual',u),('pages',u),('attr',u)]
MAX=(1<<64)-1
SPAN=1<<17
LIMIT=1<<32
rng=random.Random(150121)
counts={}
def add(k):counts[k]=counts.get(k,0)+1
for i in range(50000):
    a=SPAN*rng.randrange((1<<31)//SPAN,LIMIT//SPAN)
    mode=i%12
    b=a
    span=SPAN
    records=[(rng.randrange(15),a+4096*rng.randrange(-40,50),rng.randrange(0,40)) for _ in range(rng.randrange(1,8))]
    fb,fbsize=(a+4096*rng.randrange(-40,50),4096*rng.randrange(0,40))
    if mode==0: records=[(11,a,32)];fbsize=0
    if mode==1: records=[(rng.choice([0,11]),a,32)];fbsize=0
    if mode==2: b-=1
    if mode==3: span-=1
    if mode==4: b=LIMIT
    if mode==5: records=[(7,MAX-rng.randrange(4096),1)];fbsize=0
    if mode==6: fb,fbsize=MAX-1,4
    if mode==7: records=[(7,a+SPAN,2)];fb,fbsize=a+SPAN,SPAN
    if mode==8: records=[(7,a-4096,1)];fbsize=0
    # Independent high-precision half-open interval oracle; reject malformed
    # even if not intersecting. The C policy intentionally allows type 0 or11.
    overlap=lambda x,y,w,z: max(x,w)<min(y,z)
    expect=(
        span==SPAN and b%SPAN==0 and 1<<31<=b and b+span<=LIMIT
        and (not fbsize or (fb+fbsize<=MAX and not overlap(b,b+span,fb,fb+fbsize)))
        and all(x+4096*n<=MAX and (t in (0,11) or not(n and overlap(b,b+span,x,x+4096*n)))
                for t,x,n in records)
    )
    ds=(D*len(records))(*[D(t,0,x,0,n,0) for t,x,n in records])
    got=bool(verify(b,span,ds,C.sizeof(ds),C.sizeof(D),fb,fbsize))
    assert got==expect,(i,b,span,records,fb,fbsize,got,expect)
    add('policy_accept' if got else 'policy_refuse')
for i in range(20000):
    # Build varied PAT states; check first UC selector and untouched failure.
    modes=[rng.choice([0,1,4,5,6,7,255]) for _ in range(8)]
    word=sum(x<<(8*j) for j,x in enumerate(modes))
    bits=u(0xabad1dea)
    have=pat(word,C.byref(bits))
    if 0 not in modes:
        assert have==0 and bits.value==0xabad1dea;add('pat_refuse')
    else:
        j=modes.index(0)
        v=((j&1)<<3)|((j&2)<<3)|((j&4)<<5)
        assert have==1 and bits.value==v,(j,have,bits.value,v);add('pat_accept')
print(json.dumps(counts,sort_keys=True))
Path(sys.argv[2]).write_text(json.dumps({'seed':150121,'counts':counts,'status':'pass'},indent=2)+'\n')
