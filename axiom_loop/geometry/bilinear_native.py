"""Scratch-free parity-frame scheduling for an exact bilinear tensor.
A field chart is not a resource improvement until the reversible coordinate
changes and parity costs are counted. The scheduler retains compatible
affine frames between products, restoring all frames after the final gate.
"""
from random import Random
from .field_geometry import verify_terms

def bits(x):
    while x:
        k=(x&-x).bit_length()-1;x^=1<<k;yield k

def pivot(mask,prev=None):
    if not mask:raise ValueError("zero term")
    if prev is not None and mask>>prev[1]&1:return prev[1]
    return (mask&-mask).bit_length()-1

def transition_count(a,b):
    if a is None:return 0 if b is None else b[0].bit_count()-1
    if b is None:return a[0].bit_count()-1
    if a[1]==b[1]:return (a[0]^b[0]).bit_count()
    return a[0].bit_count()+b[0].bit_count()-2

def frame_for(term,frames):
    return tuple((m,pivot(m,f))for m,f in zip(term,frames))

def schedule(terms,*,restarts=12,seed=532):
    terms=[tuple(t)for t in terms]
    if not terms:return [],0
    rng=Random(seed);best=None;score=None
    def make(order,greedy):
        frames=(None,None,None);path=[];cost=0
        while order:
            if greedy:
                def key(i):
                    new=frame_for(terms[i],frames)
                    return sum(transition_count(f,g)for f,g in zip(frames,new))
                # Stable seeded starting order chooses among equal-distance charts.
                idx=min(range(len(order)),key=lambda j:key(order[j]))
            else:idx=0
            i=order.pop(idx);new=frame_for(terms[i],frames);cost+=sum(transition_count(f,g)for f,g in zip(frames,new));path.append((i,new));frames=new
        cost+=sum(transition_count(f,None)for f in frames)
        return path,cost
    for j in range(restarts+1):
        order=list(range(len(terms)))
        if j:rng.shuffle(order)
        path,cost=make(order,j!=0)
        if score is None or cost<score:score=cost;best=path
    return best,score

def _frame_ops(f,off,target):
    if f is None:return []
    mask,p=f
    return [(33,off+p,off+i)if target else (33,off+i,off+p)for i in bits(mask)if i!=p]
def _transition(a,b,off,target):
    if a is not None and b is not None and a[1]==b[1]:
        return _frame_ops((a[0]^b[0],a[1]),off,target)
    return _frame_ops(a,off,target)+_frame_ops(b,off,target)

def gate_list(terms,n,m,k,*,optimized=True,restarts=12):
    if any(a>>n or b>>m or w>>k or min(a,b,w)<=0 for a,b,w in terms):raise ValueError("term range")
    if optimized:path,expected=schedule(terms,restarts=restarts)
    else:
        path=[(i,frame_for(t,(None,None,None)))for i,t in enumerate(terms)]
        expected=2*sum(a.bit_count()+b.bit_count()+w.bit_count()-3 for a,b,w in terms)
    old=(None,None,None);offs=(0,n,n+m);ops=[]
    for i,fr in path:
        for j,(f,g)in enumerate(zip(old,fr)):ops+=_transition(f,g,offs[j],j==2)
        ops.append((49,fr[0][1],n+fr[1][1],n+m+fr[2][1]))
        old=fr
        if not optimized:
            for j,f in enumerate(old):ops+=_frame_ops(f,offs[j],j==2)
            old=(None,None,None)
    for j,f in enumerate(old):ops+=_frame_ops(f,offs[j],j==2)
    if sum(g[0]==33 for g in ops)!=expected:raise AssertionError("frame count")
    return ops,dict(qubits=n+m+k,ccx=len(terms),cx=expected,operations=len(ops))

def circuit_text(ops,n,m,k):
    lines=[]
    for j,(a,b)in enumerate(((0,n),(n,n+m),(n+m,n+m+k))):
        for i in range(a,b):lines.append(f"APPEND_TO_REGISTER q{i} r{j}")
        lines.append(f"REGISTER r{j}")
    for op,*q in ops:
        if op not in(17,33,49,34):raise ValueError("opcode")
        lines.append({17:'X',33:'CX',49:'CCX',34:'SWAP'}[op]+' '+' '.join(f'q{i}'for i in q))
    return "\n".join(lines)+"\n"

def verify_gate_list(ops,table,n,m,k):
    """Independent symbolic ANF evaluation of native scratch-free circuit.
    Use separate monomial sets; CCX controls must stay affine, and exact
    full quadratic output polynomials must match tensor and dirty target."""
    # monomials packed as supports of input/output variables; sums as sets
    N=n+m+k;s=[{1<<j}for j in range(N)]
    def xor(a,b):return a^b
    for op,*q in ops:
        if op==33:s[q[1]]^=s[q[0]]
        elif op==34:s[q[0]],s[q[1]]=s[q[1]],s[q[0]]
        elif op==17:s[q[0]]^={0}
        elif op==49:
            a,b,t=q
            if any(x.bit_count()>1 for x in s[a]|s[b]):return False
            v=set()
            for x in s[a]:
                for y in s[b]:
                    z=x|y
                    if z in v:v.remove(z)
                    else:v.add(z)
            s[t]^=v
        else:return False
    if any(s[j]!={1<<j}for j in range(n+m)):return False
    for t in range(k):
        expected={1<<(n+m+t)}
        for i in range(n):
            for j in range(m):
                if table[i][j]>>t&1:expected.add((1<<i)|(1<<(n+j)))
        if s[n+m+t]!=expected:return False
    return True

def _reduce_rows(a,off):
    """Operations reducing an invertible row matrix to identity."""
    a=list(a);g=[]
    for j in range(len(a)):
        k=next((k for k in range(j,len(a))if a[k]>>j&1),None)
        if k is None:raise AssertionError("singular frame")
        if k!=j:a[k],a[j]=a[j],a[k];g.append((34,off+k,off+j))
        for i in range(len(a)):
            if i!=j and a[i]>>j&1:a[i]^=a[j];g.append((33,off+j,off+i))
    if a!=[1<<i for i in range(len(a))]:raise AssertionError("frame restoration")
    return g

def adaptive_gate_list(terms,n,m,k,*,restarts=3,seed=532,weights=(1,1,1),slack=0,pivot_slack=0):
    """Keep arbitrary invertible product-coordinate bases, not just one
    parity pivot. Greedily choose a product and transform one basis vector
    in each register; update every remaining mask exactly. The final inverse
    frame is synthesized and the complete function checked separately."""
    if any(a>>n or b>>m or w>>k or min(a,b,w)<=0 for a,b,w in terms):raise ValueError("term range")
    if len(weights)!=3 or min(weights)<=0 or min(slack,pivot_slack)<0:raise ValueError("positive chart weights and nonnegative search slack")
    rng=Random(seed);best=None;score=None;offs=(0,n,n+m)
    for rep in range(restarts):
        order=list(range(len(terms)))
        if rep:rng.shuffle(order)
        rows=[list(t)for t in terms];frames=[[1<<i for i in range(d)]for d in (n,m,k)]
        ops=[]
        while order:
            def next_cost(i):return sum(w*v.bit_count()for w,v in zip(weights,rows[order[i]]))
            q=min(range(len(order)),key=next_cost)
            if slack:
                threshold=next_cost(q)+slack
                q=rng.choice([i for i in range(len(order))if next_cost(i)<=threshold])
            idx=order.pop(q);piv=[]
            for j in range(3):
                mask=rows[idx][j]
                # Minimize changes to all still-needed coordinates. Current
                # parity synthesis cost is independent of the chosen pivot.
                def cost(p):
                    others=mask^(1<<p)
                    return sum((rows[i][j]^others).bit_count()-rows[i][j].bit_count()for i in order if rows[i][j]>>p&1)
                p=min(bits(mask),key=cost)
                if pivot_slack:
                    threshold=cost(p)+pivot_slack
                    p=rng.choice([i for i in bits(mask)if cost(i)<=threshold])
                piv.append(p);other=mask^(1<<p)
                for i in bits(other):
                    frames[j][p]^=frames[j][i]
                    ops.append((33,offs[j]+p,offs[j]+i)if j==2 else (33,offs[j]+i,offs[j]+p))
                if other:
                    for i in order:
                        if rows[i][j]>>p&1:rows[i][j]^=other
            ops.append((49,piv[0],n+piv[1],n+m+piv[2]))
        for j in range(2):ops+=_reduce_rows(frames[j],offs[j])
        # frames[2] stores inverse columns of the current output basis.
        # Apply its matrix (reverse of row elimination) to current coordinates.
        inv_rows=[sum(((c>>i)&1)<<j for j,c in enumerate(frames[2]))for i in range(k)]
        ops+=list(reversed(_reduce_rows(inv_rows,offs[2])))
        cost=sum(1 if g[0]==49 else weights[0 if g[1]<n else 1 if g[1]<n+m else 2]for g in ops)
        if score is None or cost<score:score=cost;best=ops
    if best is None:best=[]
    return best,dict(qubits=n+m+k,ccx=sum(g[0]==49 for g in best),cx=sum(g[0]==33 for g in best),swap=sum(g[0]==34 for g in best),operations=len(best))

def tile_shared_left(ops,n,m,k,lanes):
    """Reuse a restored left parity chart across independent right/output lanes.

    Layout is L, R_0...R_(lanes-1), O_0...O_(lanes-1). Only affine
    transformations entirely within L are shared. Right/output affine changes
    and CCX terms are replicated lane-wise. This helper refuses arbitrary
    cross-register affine gates: the proven input is a scratch-free bilinear
    schedule whose controls and dirty output occupy distinct registers.
    """
    if min(n,m,k,lanes)<=0:raise ValueError("positive dimensions required")
    def region(q):
        if not 0<=q<n+m+k:raise ValueError("wire range")
        return 0 if q<n else 1 if q<n+m else 2
    def ix(q,lane):
        r=region(q)
        return q if r==0 else n+lane*m+q-n if r==1 else n+lanes*m+lane*k+q-n-m
    out=[]
    for op,*qs in ops:
        rs=[region(q)for q in qs]
        if op==49:
            if rs!=[0,1,2]:raise ValueError("non-bilinear CCX")
        elif op in (17,33,34):
            if len(qs)!=(1 if op==17 else 2) or len(set(rs))!=1:raise ValueError("cross-register affine operation")
        else:raise ValueError("unsupported operation")
        for lane in (range(1) if rs==[0]*len(rs) else range(lanes)):
            out.append((op,*(ix(q,lane)for q in qs)))
    return out
