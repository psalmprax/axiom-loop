"""Re-entry into an already optimized literal parity-frame trajectory.

A previous circuit is a starting certificate, not training data. The local
search retains its actual rank factors and pivot order. Exact matrix reduction,
commutation cancellation and pivot/order mutations are independent choices.
"""
from random import Random
from .bilinear_native import bits, _reduce_rows
from .field_geometry import combine

def project_literal(full,w=24):
    """Project the first tile of the R4 two-by-three local block, recover the
    derivative column map independently, and strip only linear injections."""
    m=2*w;k=6*w;out=3*w;start=m+k;dst=start+w
    chosen={**{i:i for i in range(w)},**{m+i:w+i for i in range(w)},**{dst+i:2*w+i for i in range(w)}}
    single=[];rect=[];images=[0]*w
    for op,*q in full:
        if op==33 and start<=q[0]<dst and dst<=q[1]<dst+out:
            images[q[0]-start]^=1<<(q[1]-dst);continue
        if any(start<=a<dst for a in q):raise ValueError("unsupported derivative interaction")
        if all(a in chosen for a in q):single.append((op,*(chosen[a]for a in q)))
        rect.append((op,*(a-w if a>=dst else a for a in q)))
        if op==33 and q[0]>=dst and q[1]>=dst:
            a,b=(x-dst for x in q)
            images=[v^(1<<b)if v>>a&1 else v for v in images]
        elif op==34 and min(q)>=dst:
            a,b=(x-dst for x in q)
            images=[v^((1<<a)|(1<<b))if (v>>a^v>>b)&1 else v for v in images]
        elif op==49 and any(a>=dst for a in q[:2]):raise ValueError("nonlinear output control")
        elif op not in(17,33,34,49):raise ValueError("unsupported operation")
    return single,rect,images

def recover_factors(single,w=24):
    """Recover every actual product covector and target direction in order.
    Output column frame uses the inverse of the live affine map."""
    n=3*w;rows=[1<<i for i in range(n)];inverse=[1<<i for i in range(n)]
    factors=[];pivots=[]
    for op,*q in single:
        if op==33:
            a,b=q;rows[b]^=rows[a];inverse[a]^=inverse[b]
        elif op==34:
            a,b=q;rows[a],rows[b]=rows[b],rows[a];inverse[a],inverse[b]=inverse[b],inverse[a]
        elif op==49:
            a,b,t=q;x,y,z=rows[a],rows[b],inverse[t]
            mask=(1<<w)-1
            if x>>w or y&mask or y>>(2*w) or z&((1<<(2*w))-1):raise ValueError("factor outside tile")
            factors.append((x,y>>w,z>>(2*w)));pivots.append((a,b-w,t-2*w))
        else:raise ValueError("nonlinear or affine constant")
    if rows!=[1<<i for i in range(n)]or inverse!=rows:raise ValueError("unrestored affine frame")
    return factors,pivots

def _apply_rows(A,g):
    A=list(A)
    for op,a,b in g:
        if op==33:A[b]^=A[a]
        elif op==34:A[a],A[b]=A[b],A[a]
        else:raise ValueError("linear gate")
    return A

def transpose(A):
    return [sum(((v>>i)&1)<<j for j,v in enumerate(A))for i in range(len(A))]

def dynamic_pivot_reduce(A,*,seed=0,random_ties=False,weight_bias=1):
    """Choose both pivot column and physical row; defer permutation payment.
    Previous pivot columns remain fixed because free rows are zero there."""
    n=len(A);B=list(A);free=set(range(n));cols=set(range(n));g=[];r=Random(seed)
    while cols:
        col=min(cols,key=lambda j:(sum(v>>j&1 for v in B),j))
        pivots=[i for i in sorted(free)if B[i]>>col&1]
        if not pivots:raise ValueError("singular matrix")
        ids=[i for i,v in enumerate(B)if v>>col&1]
        def score(i):return sum((B[j]^B[i]).bit_count()-B[j].bit_count()for j in ids if j!=i)+weight_bias*B[i].bit_count()
        val=min(map(score,pivots));ties=[i for i in pivots if score(i)==val];p=r.choice(ties)if random_ties else ties[0]
        for j in ids:
            if j!=p:B[j]^=B[p];g.append((33,p,j))
        free.remove(p);cols.remove(col)
    for i in range(n):
        if B[i]!=1<<i:
            j=B.index(1<<i);B[i],B[j]=B[j],B[i];g.append((34,i,j))
    if _apply_rows(A,g)!=[1<<i for i in range(n)]:raise AssertionError("dynamic linear reduction")
    return g

def linear_reduce(A,*,seed=0,variants=4):
    """Reduce an invertible binary map using bidirectional weight elimination.
    Column operations become reversed transposed row operations at output.
    Cost is literal CX+SWAP count, with a conventional fallback."""
    n=len(A);ident=[1<<i for i in range(n)];best=_reduce_rows(A,0);r=Random(seed)
    for j in range(4):
        for flip in (False,True):
            source=transpose(A)if flip else A
            g=dynamic_pivot_reduce(source,seed=seed+j,random_ties=bool(j),weight_bias=j%2)
            if flip:g=[(op,b,a)for op,a,b in reversed(g)]
            if _apply_rows(A,g)!=ident:raise AssertionError("transpose reduction")
            if len(g)<len(best):best=g
    for rep in range(variants):
        B=list(A);left=[];right=[]
        while True:
            C=transpose(B);moves=[];gain=0
            for side,rows in enumerate((B,C)):
                for i,u in enumerate(rows):
                    for j,v in enumerate(rows):
                        if i==j:continue
                        d=v.bit_count()-(v^u).bit_count()
                        if d>gain:gain=d;moves=[(side,i,j)]
                        elif d==gain and d>0:moves.append((side,i,j))
            if not gain:break
            side,i,j=moves[0]if rep==0 else r.choice(moves)
            if side==0:B[j]^=B[i];left.append((33,i,j))
            else:
                C[j]^=C[i];B=transpose(C);right.append((33,j,i))
        tail=min((_reduce_rows(B,0),dynamic_pivot_reduce(B,seed=seed+rep,random_ties=bool(rep))),key=len)
        left+=tail
        g=left+list(reversed(right))
        if _apply_rows(A,g)!=ident:raise AssertionError("bidirectional linear reduction")
        if len(g)<len(best):best=g
    return best

def optimize_linear_runs(ops,w=24,seed=0):
    """Only resynthesize exact consecutive affine segments, using their
    physical row matrices. Unchanged nonlinear stamps remain in place."""
    result=[];run=[];old_count=0;new_count=0
    def flush():
        nonlocal old_count,new_count
        out=[]
        for lane in range(3):
            loc=[(op,a%w,b%w)for op,a,b in run if a//w==lane]
            if any(a//w!=b//w for op,a,b in run):raise ValueError("cross-tile affine map")
            if len(loc)>=10:
                A=_apply_rows([1<<j for j in range(w)],loc)
                # reduction of A is A^-1; reverse to implement A.
                cand=list(reversed(linear_reduce(A,seed=seed+lane,variants=12 if len(loc)>70 else 3)))
                if _apply_rows([1<<j for j in range(w)],cand)!=A:raise AssertionError("linear synthesis")
                if len(cand)<len(loc):loc=cand
            out.extend((op,a+lane*w,b+lane*w)for op,a,b in loc)
        old_count+=len(run);new_count+=len(out);result.extend(out);run.clear()
    for g in ops:
        if g[0]==49:flush();result.append(g)
        elif g[0]in(33,34):run.append(g)
        else:raise ValueError("unsupported affine run")
    flush()
    return result,old_count-new_count

def commute(a,b):
    if a==b:return True
    if not set(a[1:])&set(b[1:]):return True
    if a[0]==33 and b[0]==33:return a[1]!=b[2] and b[1]!=a[2]
    if a[0]==49 and b[0]==33:a,b=b,a
    if a[0]==33 and b[0]==49:return a[2] not in b[1:3] and a[1]!=b[3]
    if a[0]==49 and b[0]==49:return a[3]not in b[1:3] and b[3]not in a[1:3]
    return False

def prune_pairs(ops):
    """Cancel only identical affine gates through certified commuting gates."""
    out=[];removed=0
    for g in ops:
        if g[0]in(33,34):
            found=None
            for j in range(len(out)-1,-1,-1):
                h=out[j]
                if g==h:found=j;break
                if not commute(g,h):break
            if found is not None:out.pop(found);removed+=2;continue
        out.append(g)
    return out,removed

def ordered_schedule(terms,order,preferred,w=24,*,lookahead=99,penalty=0,dynamic_terminal=False):
    """Replay pivots in a proposed term order, retaining the actual parent's
    pivot when valid. If a preference becomes invalid, select a coordinate by
    remaining parity weight and an optional restoration penalty."""
    rows=[list(t)for t in terms];frames=[[1<<i for i in range(w)]for _ in range(3)]
    ops=[];used=[]
    for pos,i in enumerate(order):
        after=order[pos+1:pos+1+lookahead];all_after=order[pos+1:];piv=[]
        for j in range(3):
            mask=rows[i][j]
            pref=preferred[i][j] if preferred is not None else -1
            if 0<=pref<w and mask>>pref&1:p=pref
            else:
                def cost(p):
                    delta=mask^(1<<p)
                    f=frames[j][p]^combine(frames[j],delta)
                    return sum((rows[z][j]^delta).bit_count()-rows[z][j].bit_count()for z in after if rows[z][j]>>p&1)+penalty*(f.bit_count()-frames[j][p].bit_count())
                p=min(bits(mask),key=cost)
            piv.append(p);other=mask^(1<<p)
            for a in bits(other):
                frames[j][p]^=frames[j][a]
                off=j*w;ops.append((33,off+p,off+a)if j==2 else(33,off+a,off+p))
            if other:
                for z in all_after:
                    if rows[z][j]>>p&1:rows[z][j]^=other
        used.append((i,tuple(piv)));ops.append((49,piv[0],w+piv[1],2*w+piv[2]))
    def tail(A,off):
        g=_reduce_rows(A,off)
        if dynamic_terminal:
            t=dynamic_pivot_reduce(A,weight_bias=1)
            t=[(op,a+off,b+off)for op,a,b in t]
            if len(t)<len(g):g=t
        return g
    for j in (0,1):ops+=tail(frames[j],j*w)
    ops+=list(reversed(tail(transpose(frames[2]),2*w)))
    outpref=[None]*len(terms)
    for i,p in used:outpref[i]=p
    return ops,outpref
