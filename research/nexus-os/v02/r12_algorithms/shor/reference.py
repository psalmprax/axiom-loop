"""Dense independent register oracle, modular permutation and FFT."""
import ctypes as c
import json, math, sys, hashlib
from fractions import Fraction
from pathlib import Path
import numpy as np

def oracle(n,a,t):
    m=1<<t;w=1<<(n-1).bit_length()
    psi=np.zeros((m,w),complex);psi[:,1]=1/math.sqrt(m)
    for b in range(t):
        fac=pow(a,1<<b,n)
        perm=[fac*j%n if j<n else j for j in range(w)]
        assert sorted(perm)==list(range(w))
        for x in range(m):
            if x>>b&1:
                old=psi[x].copy()
                psi[x,perm]=old
    inv=np.fft.fft(psi,axis=0)/math.sqrt(m)
    p=np.sum(abs(inv)**2,axis=1)
    actual=next(j for j in range(1,n) if pow(a,j,n)==1)
    def reconstruction(y):
        # Build convergents from exact Fraction residue via independent numerator recurrence.
        v=Fraction(y,m);coeff=[]
        while True:
            k=v.numerator//v.denominator;coeff.append(k);v-=k
            if not v:break
            v=1/v
        for i in range(len(coeff)):
            r=Fraction(coeff[i])
            for j in range(i-1,-1,-1):
                r=coeff[j]+1/r
            d=r.denominator
            if d>=n:break
            if d>1 and d%actual==0:return actual
        return 0
    rs=[reconstruction(y) for y in range(m)]
    def split(r):
        if r==0 or r%2:return(0,0)
        q=pow(a,r//2,n)
        if q in (1,n-1):return(0,0)
        f=sorted((math.gcd(q-1,n),math.gcd(q+1,n)))
        return tuple(f) if f[0]>1 and f[1]<n and f[0]*f[1]==n else (0,0)
    factors=[split(r) for r in rs]
    eligible=[i for i in range(m) if rs[i] and p[i]>1e-14]
    modals=np.where(p>=max(p)-1e-14)[0]
    best=-1
    if eligible:
        admitted=[i for i in eligible if factors[i]!=(0,0)]
        pool=admitted or eligible
        maxp=max(p[i] for i in pool)
        best=min(i for i in pool if p[i]>=maxp-1e-14)
    ppb=lambda x:int(x*1e9+0.5)
    result=[n,a,t,m,int(modals[0]),ppb(p[modals[0]]),best,ppb(p[best]) if best>=0 else 0,
            rs[best] if best>=0 else 0,*(factors[best] if best>=0 else (0,0)),
            ppb(sum(p[i] for i in range(m) if rs[i])),ppb(sum(p[i] for i in range(m) if factors[i]!=(0,0))),
            ppb(sum(p)),(n-1).bit_length(),sum(x>1e-14 for x in p)]
    return p,result

def main(libpath,receipt):
    lib=c.CDLL(str(Path(libpath).resolve()))
    fn=lib.nx_shor;fn.argtypes=[c.POINTER(c.c_uint32),c.c_size_t,c.POINTER(c.c_int64)];fn.restype=c.c_uint32
    dist=lib.nx_shor_distribution;dist.argtypes=[c.c_uint32,c.c_uint32,c.c_uint32,c.POINTER(c.c_double)];dist.restype=c.c_uint32
    count=bins=factor_runs=order_only=0;worst=0.0;example={}
    for n in (15,21):
        for a in range(2,n):
            if math.gcd(n,a)!=1:continue
            for t in (4,5,6):
                m=1<<t;r=(c.c_int64*16)();p=(c.c_double*m)()
                assert fn((c.c_uint32*3)(n,a,t),3,r)==0
                assert dist(n,a,t,p)==0
                exp,expected=oracle(n,a,t)
                worst=max(worst,max(abs(np.array(p)-exp)))
                assert max(abs(np.array(p)-exp))<1e-13
                assert list(r)==expected,(n,a,t,list(r),expected)
                count+=1;bins+=m;factor_runs+=r[9]>0;order_only+=r[8]>0 and r[9]==0
                if (n,a,t) in [(15,2,4),(21,2,6),(21,4,6),(15,14,6)]:example[f"{n},{a},{t}"]=list(r)
    hostile=0
    for args in [(14,3,4),(15,5,5),(21,7,5),(21,0,4),(21,21,4),(21,2,3),(21,2,7),(15,2,4,77),(15,2)]:
        r=(c.c_int64*16)(*([123]*16));old=list(r)
        assert fn((c.c_uint32*len(args))(*args),len(args),r)!=0 and list(r)==old
        hostile+=1
    out={"schema":"nexus.shor.verified.toy.v1","source_sha256":hashlib.sha256((Path(__file__).parent/"algorithm.rs").read_bytes()).hexdigest(),
         "cases":count,"phase_bins":bins,"max_probability_absolute_error":worst,"factor_bearing_runs":factor_runs,
         "order_only_runs":order_only,"hostile_refusals":hostile,"examples":example,"oracle":"independent dense controlled permutations + FFT, exact Fraction convergents and verified order","hardware":False}
    Path(receipt).write_text(json.dumps(out,indent=2)+"\n");print(json.dumps(out))
if __name__=="__main__":main(*sys.argv[1:])
