"""Independent BCH designed-distance proof using pinned APEDP field multiplication.
No producer polynomial construction or syndrome enumeration imported.
"""
from pathlib import Path
import hashlib,json,sys
from css_verify import P,ROOT,REPO,COMMIT,apedp,reduce_rows,member,orth,digest,require
FIELD_PIN='d0e9c2798d0007e37780ab388ac2697fda5ffdc96daba594010280c78d8bafc8'
def verify_matrix(path):
    ap=apedp();require(hashlib.sha256((REPO/'apedp_dyn/omega_field_isotopy_certificate.py').read_bytes()).hexdigest()==FIELD_PIN,'field verifier source mismatch')
    from apedp_dyn.omega_field_isotopy_certificate import product
    a=json.loads(Path(path).read_text());m,n,t,k=(a[x]for x in('m','n','t','k'));p=a['primitive_polynomial']
    require(all(type(x)is int for x in(m,n,t,k,p))and n==(1<<m)-1 and p.bit_length()==m+1 and p&1,'BCH parameters')
    powers=[1]
    for _ in range(n-1):powers.append(product(powers[-1],2,p))
    require(len(set(powers))==n and set(powers)==set(range(1,n+1))and product(powers[-1],2,p)==1 and powers==a['alpha_powers'],'primitive field cycle mismatch')
    # Every nonzero element lies in cyclic unit group; all nonzero have inverse.
    H=[int(x,16)for x in a['H']];B=reduce_rows(H)
    require(len(B)==len(H)==len(ap.basis(H))==a['rank_H']and n-2*len(B)==k,'CSS dimension mismatch')
    require(all(0<x<1<<n for x in H)and all(orth(x,H)and not any(ap.symplectic(n,x,y<<n)for y in H)for x in H),'CSS dual containment')
    # Independently derive coordinate rows for each consecutive root exponent
    # e=1..2t, and check row space membership. Distinct nonzero support
    # points yield invertible shifted Vandermonde for arbitrary w<=2t.
    root_rows=0
    for e in range(1,2*t+1):
        for j in range(m):
            r=sum(1<<i for i in range(n)if (powers[(e*i)%n]>>j)&1)
            require(member(r,B),'missing consecutive BCH root check')
            root_rows+=1
    lx=[int(x,16)for x in a['logical_X']];lz=[int(x,16)for x in a['logical_Z']]
    require(len(lx)==len(lz)==k and all(0<x<1<<n and orth(x,H)for x in lx+lz),'logical normalizer')
    for i,x in enumerate(lx):
        for j,z in enumerate(lz):require(((x&z).bit_count()%2)==(i==j)and ap.symplectic(n,x,z<<n)==(i==j),'logical pairing')
    require(len(reduce_rows(H+lx))==len(H)+k and len(reduce_rows(H+lz))==len(H)+k,'logical quotient basis')
    return dict(passed=True,file=Path(path).name,raw_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),n=n,k=k,t=t,designed_distance_lower=2*t+1,rank_H=len(H),primitive_cycle_verified=n,root_coordinate_rows_verified=root_rows,logical_pair_checks=k*k,apedp_commit=COMMIT,apedp_field_sha256=FIELD_PIN,scope='BCH Vandermonde exact distance lower bound; no claim exact distance witness or decoder circuit noise')
def main():
    directory=P.parent/'rate-bound/output';rows=[verify_matrix(q)for q in sorted(directory.glob('*matrix.json'))]
    require(len(rows)>=4,'missing BCH artifacts')
    out=dict(passed=True,problem_id='6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116',rows=rows)
    (P/'bch-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps([(r['n'],r['k'],r['designed_distance_lower'])for r in rows]))
if __name__=='__main__':main()
