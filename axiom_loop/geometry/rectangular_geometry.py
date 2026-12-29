"""Re-feed a literal scratch-free bilinear circuit and infer Cartesian tiling.

The inferred pattern is a certificate about the exact operator, not a hint
from a known field or training data. Unsupported higher-degree or cross-tile
dependencies fail closed. Shared coordinate frames are replayed once per
actual register rather than once per product.
"""
from collections import defaultdict
from .bilinear_native import bits

def literal_bilinear_table(ops,n,m,k):
    N=n+m+k;s=[{1<<j}for j in range(N)]
    for op,*q in ops:
        if len(set(q))!=len(q)or any(not 0<=i<N for i in q):raise ValueError("wire range/alias")
        if op==33 and len(q)==2:s[q[1]]^=s[q[0]]
        elif op==34 and len(q)==2:s[q[0]],s[q[1]]=s[q[1]],s[q[0]]
        elif op==17 and len(q)==1:s[q[0]]^={0}
        elif op==49 and len(q)==3:
            a,b,t=q
            if any(x.bit_count()>1 for x in s[a]|s[b]):raise ValueError("non-affine controls")
            for x in s[a]:
                for y in s[b]:
                    term=x|y
                    if term in s[t]:s[t].remove(term)
                    else:s[t].add(term)
        else:raise ValueError("unsupported operation")
    if any(s[i]!={1<<i}for i in range(n+m)):raise ValueError("input not restored")
    T=[[0]*m for _ in range(n)]
    for h in range(k):
        old=1<<(n+m+h)
        if old not in s[n+m+h]:raise ValueError("dirty target missing")
        for t in s[n+m+h]-{old}:
            if t.bit_count()!=2:raise ValueError("non-bilinear target")
            i,j=map(int,bits(t))
            if i>=n or not n<=j<n+m:raise ValueError("cross-register dependency")
            T[i][j-n]^=1<<h
    return T

def infer_rectangular(T):
    n=len(T);m=len(T[0])if n else 0
    if not n or not m or any(len(row)!=m for row in T):return None
    k=max((v.bit_length()for r in T for v in r),default=0)
    if not k:return None
    groups=defaultdict(list)
    for j in range(m):
        l=0;o=0
        for i in range(n):
            if T[i][j]:l|=1<<i;o|=T[i][j]
        if not l or not o:return None
        groups[(l,o)].append(j)
    L=sorted({l for l,o in groups},key=lambda v:(v&-v).bit_length())
    O=sorted({o for l,o in groups},key=lambda v:(v&-v).bit_length())
    def partition(xs,width):
        seen=0
        for x in xs:
            if seen&x:return False
            seen|=x
        return seen==(1<<width)-1
    if not partition(L,n)or not partition(O,k)or len(groups)!=len(L)*len(O):return None
    d={x.bit_count()for x in L+O}|{len(v)for v in groups.values()}
    if len(d)!=1:return None
    w=d.pop();left=[list(bits(x))for x in L];output=[list(bits(x))for x in O]
    coeff=[[groups[l,o]for l in L]for o in O];tile=None
    for j,oo in enumerate(output):
        for i,ll in enumerate(left):
            rr=coeff[j][i]
            t=[[sum(((T[a][b]>>c)&1)<<z for z,c in enumerate(oo))for b in rr]for a in ll]
            if tile is None:tile=t
            elif t!=tile:return None
    return dict(width=w,left=left,right=coeff,output=output,tile=tile)

def expand_tile(ops,chart):
    """Apply one common tile schedule over the discovered rectangular product.
    Layout is the physical coordinate mapping recovered from the literal
    tensor. No assumed contiguity. All input/dirty target charts restore."""
    w=chart['width'];L=chart['left'];R=chart['right'];O=chart['output']
    n=sum(map(len,L));m=sum(len(x)for row in R for x in row)
    def region(q):
        if not 0<=q<3*w:raise ValueError("wire range")
        return q//w
    out=[]
    for op,*qs in ops:
        rs=[region(q)for q in qs]
        if op==49 and rs==[0,1,2]:
            a,b,c=(q%w for q in qs)
            out.extend((49,ll[a],n+R[j][i][b],n+m+oo[c])for i,ll in enumerate(L)for j,oo in enumerate(O))
        elif op in (17,33,34)and len(qs)==(1 if op==17 else 2)and len(set(rs))==1:
            side=rs[0];registers=L if side==0 else [r for row in R for r in row]if side==1 else O
            offset=(0,n,n+m)[side]
            out.extend((op,*(offset+reg[q%w]for q in qs))for reg in registers)
        else:raise ValueError("unshareable gate")
    return out

def fuse_linear_inputs(ops,n,m,k,images):
    """Inject a fixed linear contribution at its sparsest exact output frame.
    Extra input bits are untouched controls, between RHS and outputs. A
    separate affine trajectory for each column guarantees final target map.
    Only output-to-output affine gates alter the contribution frame."""
    start=n+m;extra=len(images)
    if any(v<0 or v>>k for v in images):raise ValueError("linear image")
    state=list(images);best=[(v.bit_count(),0,v)for v in state]
    for pos,(op,*q)in enumerate(ops,1):
        if op==49:
            if q[0]>=start or q[1]>=start or q[2]<start:raise ValueError("non-bilinear gate")
        elif op in(33,34):
            if (q[0]>=start)!=(q[1]>=start):raise ValueError("mixed affine gate")
            if q[0]>=start:
                a,b=(i-start for i in q)
                for j,v in enumerate(state):
                    if op==33:
                        if v>>a&1:v^=1<<b
                    elif (v>>a^v>>b)&1:v^=(1<<a)|(1<<b)
                    state[j]=v
                    if v.bit_count()<best[j][0]:best[j]=(v.bit_count(),pos,v)
        elif op!=17:raise ValueError("unsupported gate")
    if state!=list(images):raise ValueError("output frame not restored")
    inject=defaultdict(list)
    for j,(_,pos,v)in enumerate(best):
        inject[pos].extend((33,start+j,start+extra+h)for h in bits(v))
    full=[]
    for i,(op,*qs)in enumerate(ops):
        full+=inject[i];full.append((op,*(q+extra if q>=start else q for q in qs)))
    full+=inject[len(ops)]
    return full,dict(append_cost=sum(v.bit_count()for v in images),fused_cost=sum(t[0]for t in best),distinct_injection_points=len(inject)-int(len(ops) in inject and not inject[len(ops)]),columns=best)
