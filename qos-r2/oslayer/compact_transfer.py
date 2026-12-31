"""Exact run-length observable transfer for the fixed 10M phase chain.

This computes all nine R1 Pauli means analytically with bounded integer
2x2 matrix products. It neither expands the circuit nor executes native
basis samples; those separate proof artifacts are required for cached
native receipts.
"""
from functools import lru_cache
from qos100k.stream10m.service import validate
MAX_ODD_BITS=4096

def _normalize(a,e):
    if not any(a):return tuple(a),0
    q=min((abs(x)&-abs(x)).bit_length()-1 for x in a if x)
    a=tuple(x>>q for x in a)
    if any(abs(x).bit_length()>MAX_ODD_BITS for x in a):raise OverflowError("transfer coefficient cap")
    return a,e+q

def _mul(a,b):
    x,e=a;y,f=b
    return _normalize((x[0]*y[0]+x[1]*y[2],x[0]*y[1]+x[1]*y[3],x[2]*y[0]+x[3]*y[2],x[2]*y[1]+x[3]*y[3]),e+f)

def _pow(a,t):
    b=((1,0,0,1),0);work=0
    while t:
        if t&1:b=_mul(b,a);work+=1
        t>>=1
        if t:a=_mul(a,a);work+=1
    return b,work

@lru_cache(maxsize=256)
def _block_matrix(cubic,x,z):
    # Independent truth table for the literal original polynomial:
    # ab+bc+cd + cubic * ab(c+d), arithmetic mod 2.
    def p(v):
        a,b,c,d=(v>>i&1 for i in range(4))
        return (a*b+b*c+c*d+int(cubic)*a*b*(c+d))&1
    out=[0]*4
    for v in range(16):
        phase=p(v)^p(v^x)^((v&z).bit_count()&1)
        out[2*(v&1)+(v>>3)]+=(-1 if phase else 1)
    return _normalize(out,0)

def _x(q,j,n):
    if q in (3,7):return 1
    if q in (0,6):return int(j==0)
    if q in (1,8):return int(j==n-2)
    if q==2:return int(j%3==1)
    if q==5:return int(j in (0,1))
    return 0
def _z(q,j,n,k):
    if q==4:return 1
    if q==5:return int(j in (0,1))
    if q==6:return int(j==0)
    if q==7:return int((j in (0,n-1))^(j<3*k and j%3==2)^(0<j<=3*k and j%3==0))
    if q==8:return int(j in (n-3,n-1))
    return 0
def _pattern(q,i,n,k):
    a=3*i;x=sum(_x(q,a+j,n)<<j for j in range(4));z=sum(_z(q,a+j,n,k)<<j for j in range(3))
    return i<k,x,z

def analytic_means(req):
    validate(req);n=req["qubits"];k=req["cubic_tiles"];m=(n-1)//3
    # Pattern changes occur only at the first tile, cubic boundary and last
    # tile. Periodic mask classes are constant within these open stretches:
    # all physical offsets are j=3i+r. Query 7's first-offset Z includes i=k,
    # second-offset Z ends at i=k-1. Tail X/Z corrections occur only at m-1.
    cuts=sorted({0,min(1,m),k,min(k+1,m),max(0,m-1),m})
    out=[];units=0;runs=0
    for q in range(9):
        v=((1,0,1,0),0)  # we use first row after left-multiplying below
        vec=(1,1);exp=0;overlap=0;qw=0
        for a,b in zip(cuts,cuts[1:]):
            if a==b:continue
            patt=_pattern(q,a,n,k)
            if patt!=_pattern(q,b-1,n,k):raise ArithmeticError("run partition mismatch")
            count=b-a;M,w=_pow(_block_matrix(*patt),count)
            row,e=M
            vec,exp=_normalize((vec[0]*row[0]+vec[1]*row[2],vec[0]*row[1]+vec[1]*row[3]),exp+e)
            overlap+=count*(patt[1]&patt[2]).bit_count();qw+=w+1;runs+=1
        tz=_z(q,n-1,n,k);overlap+=tz*_x(q,n-1,n)
        s=vec[0]+(-vec[1] if tz else vec[1])
        if not s:mean=(0,0)
        else:
            if overlap&1:raise ArithmeticError("nonzero odd-Y real-phase expectation")
            if overlap%4==2:s=-s
            a=abs(s);tzp=(a&-a).bit_length()-1
            if a!=1<<tzp or n-exp-tzp<0:raise ArithmeticError("unexpected dyadic mean")
            mean=(1 if s>0 else -1,n-exp-tzp)
        units+=qw
        out.append({"query":q,"numerator":mean[0],"denominator_exponent":mean[1]})
    return {"passed":True,"scope":"exact bounded analytical Pauli means of fixed phase-chain only; no native gate expansion or physical samples",
            "observables":out,"matrix_products":units,"constant_pattern_runs":runs,"literal_tile_iterations_replaced":9*m}
