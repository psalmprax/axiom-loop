"""Opt-in finite integer lattice atlas certificate and minimal conductor reconstruction."""
import sys,json,hashlib,math
from pathlib import Path
import sympy as sp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lattice'))
try:from . import crt_bridge as atlas
except ImportError:import crt_bridge as atlas

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def contained(A,B):
    # Every generator of A lies in lattice B; both full-rank exact integer bases.
    return all(x.q==1 for x in B.inv()*A)
def certify_atlas(data):
    n,N,D,ls=atlas.validate(data);r=atlas.reconstruct(data);H=atlas.mat(r['integral_hnf']);I=sp.eye(n)
    atlas.need(contained(N*I,H),'source conductor not contained')
    exponents={};reduced=[]
    for q,c in zip(ls,r['locals'],strict=True):
        p,a=q['p'],q['a'];C=atlas.mat(c['preimage_hnf']);m=p**a
        # Independently validate equality of local preimages using both lattice inclusions.
        G=atlas.from_matrix_cols(n,q['generators'])
        atlas.need(contained(m*I,C) and contained(G,C),'incorrect local preimage')
        S=atlas.hnf((m*I).row_join(H),n)
        atlas.need(contained(S,C) and contained(C,S),'global/local image mismatch')
        e=next(k for k in range(a+1) if contained(p**k*I,C));exponents[str(p)]=e
        if e:
            m2=p**e;reduced.append({'p':p,'a':e,'generators':atlas.arr(atlas.residues(G,m2))})
    minimal=math.prod(int(p)**e for p,e in exponents.items());ind=math.lcm(*(int(x.q)for x in H.inv()))
    atlas.need(minimal==ind,'minimal conductor independent check failed')
    compact={'n':n,'N':minimal,'D':D,'locals':reduced};q=atlas.reconstruct(compact)
    atlas.need(q['integral_hnf']==r['integral_hnf'],'minimal chart reconstruction differs')
    g=math.gcd(D,*(abs(int(x))for x in H));den=D//g;HH=H/g
    atlas.need(math.lcm(*(int(x.q)for x in H/D))==den,'minimal rational denominator mismatch')
    atlas.need(HH/den==H/D,'rational lattice scaling changes source')
    c={'schema':'finite-embedded-integral-atlas/v1','source_sha256':digest(data),'integral_hnf':r['integral_hnf'],'index':r['index'],'minimal_conductor':minimal,'minimal_prime_exponents':exponents,'compact_atlas':compact,'minimal_rational_denominator':den,'canonical_rational_numerator_hnf':atlas.arr(HH)}
    c['certificate_sha256']=digest(c);return c
def verify_atlas(data,c):
    try:return certify_atlas(data)==c
    except (atlas.Refused,ValueError,TypeError,KeyError,AttributeError,IndexError):return False
