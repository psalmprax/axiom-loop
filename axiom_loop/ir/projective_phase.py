"""A bounded exact gauge-free consumer of projective word values.

Read-only carry (a,b), unscaled locator d and value k are separate physical
words. On nonzero carry the normalizing scale is a or b. Root predicates are
scale-invariant, masked field values are not in general. For exponent 0,1,2
(1, Frobenius powers), a direct diagonal phase applies the required scale
without any retained chart flag or extra clean/dirty wire. Dirty borrowing
uses only inactive existing input bits and restores them exactly. This is
not a compiled SE/outer/finish replacement or a physical DQI-width result.
"""
from collections import Counter


def mul(a,b):
    z=set()
    for x in a:
        for y in b:
            k=x|y
            if k in z:z.remove(k)
            else:z.add(k)
    return z


def prod(seq):
    out={0}
    for x in seq:out=mul(out,x)
    return out


def poly(field,mask,degree):
    m=field.degree;field.check(mask)
    if degree not in (0,1,2) or not 2<=m<=4:raise ValueError('bounded phase model')
    root=prod(({0,1<<(2*m+i)} for i in range(m)))
    k={1<<(3*m+i) for i in range(m) if mask>>i&1}
    if degree==0:return mul(root,k)
    def bank(offset):
        terms=set()
        for i in range(m):
            v=1<<i
            if degree==2:v=field.mul(v,v)
            for j in range(m):
                if (field.mul(v,1<<j)&mask).bit_count()&1:terms^={1<<(offset+i)|1<<(3*m+j)}
        return terms
    # λ^degree k = a^degree k XOR [a=0] b^degree k.
    a0=prod(({0,1<<i} for i in range(m)))
    return mul(root,bank(0)^mul(a0,bank(m)))


def toggle(n,controls,target):
    controls=tuple(controls)
    if len(set(controls+(target,)))!=len(controls)+1 or any(not 0<=i<n for i in controls+(target,)):raise ValueError('toggle scope')
    k=len(controls)
    if k<=2:return [({0:17,1:33,2:49}[k],controls+(target,),None,None)]
    dirty=next((x for x in range(n) if x not in controls and x!=target),None)
    if dirty is None:raise ValueError('no internal borrowed bit')
    split=(k+1)//2
    a=toggle(n,controls[:split],dirty);b=toggle(n,controls[split:]+(dirty,),target)
    return a+b+a+b


def emit(field,mask,degree):
    n=4*field.degree;gates=[]
    for term in sorted(poly(field,mask,degree)):
        cs=tuple(i for i in range(n) if term>>i&1)
        if len(cs)<=3:
            if not cs:raise ValueError('global phase unsupported')
            gates.append(({1:16,2:32,3:48}[len(cs)],cs,None,None))
        else:
            bit=next((i for i in range(n) if i not in cs),None)
            if bit is None:raise ValueError('no internal phase target')
            phase=(16,(bit,),None,None);ops=toggle(n,cs,bit)
            # phase(d) phase(d XOR monomial), then restore dirty d.
            gates += [phase]+ops+[phase]+ops
    return gates


def oracle(field,mask,degree,state):
    m=field.degree;q=(1<<m)-1;a,b,d,k=[(state>>i*m)&q for i in range(4)]
    lam=a or b
    # Nonzero carry is source premise; e=0 merely extends independently over
    # zero carry, not a proof of decoder behavior there.
    if d:return 0
    if degree==1:k=field.mul(lam,k)
    elif degree==2:k=field.mul(field.mul(lam,lam),k)
    return (k&mask).bit_count()&1


def resources(gates):
    c=Counter(g[0] for g in gates)
    return {name:c[op] for name,op in [('X',17),('CX',33),('CCX',49),('Z',16),('CZ',32),('CCZ',48)]}


def compact_toggle(n,controls,target):
    """Use linear-size dirty chain where enough inactive existing inputs remain."""
    cs=tuple(controls);k=len(cs)
    if len(set(cs+(target,)))!=k+1:raise ValueError('control overlap')
    spare=[x for x in range(n) if x not in cs and x!=target]
    if k<=2:return toggle(n,cs,target)
    if len(spare)<k-2:
        # Balanced pair cancellation; each subproblem has plenty of borrowed
        # wires, namely controls of the other half. All are restored.
        if not spare:raise ValueError('no internal borrowed bit')
        d=spare[0];split=(k+1)//2;a=compact_toggle(n,cs[:split],d);b=compact_toggle(n,cs[split:]+(d,),target)
        return a+b+a+b
    chain=[(49,(cs[0],cs[1],spare[0]),None,None)]
    chain += [(49,(spare[i-1],cs[i+1],spare[i]),None,None) for i in range(1,k-2)]
    top=(49,(spare[k-3],cs[-1],target),None,None);short=chain[1:]
    return chain+[top]+chain[::-1]+short+[top]+short[::-1]


def positive_phase(n,controls):
    cs=tuple(controls)
    if 1<=len(cs)<=3:return [({1:16,2:32,3:48}[len(cs)],cs,None,None)]
    bit=next((x for x in range(n) if x not in cs),None)
    if bit is None:raise ValueError('no internal phase target')
    phase=(16,(bit,),None,None);ops=compact_toggle(n,cs,bit)
    return [phase]+ops+[phase]+ops


def matrix_to_cx(rows,offset):
    """Row Gauss-Jordan synthesis for an invertible binary map, reversed.

    Return input-to-output operations (output bit i = row_i·input).
    """
    a=list(rows);n=len(a);g=[]
    def add(src,dst):a[dst]^=a[src];g.append((33,(offset+src,offset+dst),None,None))
    for i in range(n):
        p=next((k for k in range(i,n) if a[k]>>i&1),None)
        if p is None:raise ValueError('noninvertible mask map')
        if p!=i:add(p,i);add(i,p);add(p,i)
        for k in range(n):
            if k!=i and a[k]>>i&1:add(i,k)
    if a!=[1<<i for i in range(n)]:raise ValueError('matrix reduction')
    return g[::-1]


def compressed_mask_rows(field,mask,degree):
    """Invertible mask-specific bilinear pairing under degree 1 or 2."""
    m=field.degree;field.check(mask)
    if not mask or degree not in (1,2):raise ValueError('nonzero pairing mask')
    rows=[]
    for i in range(m):
        x=1<<i
        if degree==2:x=field.mul(x,x)
        rows.append(sum(1<<j for j in range(m) if (field.mul(x,1<<j)&mask).bit_count()&1))
    return rows


def emit_factored(field,mask,degree):
    """Factor negative root/chart conditions and compress bilinear parity.

    No expansion of zero predicates; works up to the 12-bit target geometry.
    Returning all inputs, including borrowed temporary bits, is mandatory.
    """
    m=field.degree;n=4*m;field.check(mask)
    if degree not in (0,1,2) or not 2<=m<=12:raise ValueError('factored model scope')
    if not mask:return []
    root=tuple(range(2*m,3*m));zero=[(17,(i,),None,None) for i in root]
    if degree==0:
        ks=[3*m+i for i in range(m) if mask>>i&1];mix=[(33,(q,ks[0]),None,None) for q in ks[1:]]
        return mix+zero+positive_phase(n,root+(ks[0],))+zero+mix[::-1]
    mix=matrix_to_cx(compressed_mask_rows(field,mask,degree),3*m)
    low=tuple(range(m));flip=[(17,(i,),None,None) for i in low]
    a=[g for i in range(m) for g in positive_phase(n,root+(i,3*m+i))]
    b=[g for i in range(m) for g in positive_phase(n,root+low+(m+i,3*m+i))]
    return mix+zero+a+flip+b+flip+zero+mix[::-1]


def guarded_echo(n,guard,terms,dirty):
    """Apply phase guard_product * XOR(parity monomials) via borrowed echo.

    Dirty initial value cancels from each diagonal term; controls can be
    borrowed by submacros but are restored by every toggle. No extra wire.
    """
    guard=tuple(guard);terms=[tuple(t) for t in terms]
    if dirty in guard or any(dirty in t or not 1<=len(t)<=2 or len(set(t))!=len(t) for t in terms):raise ValueError('echo dependence')
    t=compact_toggle(n,guard,dirty)
    u=[({1:32,2:48}[len(term)],(dirty,)+term,None,None) for term in terms]
    return t+u+t+u


def emit_echo_factored(field,mask,degree):
    """Share the dirty root/branch conjunction across bilinear phase terms.

    Compared with one multi-controlled phase per term, use two dirty echoes
    per branch-group. The high-branch pairing uses two disjoint groups so a
    borrowed target is absent from each group's phase controls.
    """
    m=field.degree;n=4*m;field.check(mask)
    if degree not in (0,1,2) or not 2<=m<=12:raise ValueError('factored model scope')
    if not mask:return []
    root=tuple(range(2*m,3*m));zero=[(17,(i,),None,None) for i in root]
    if degree==0:
        ks=[3*m+i for i in range(m) if mask>>i&1]
        return zero+guarded_echo(n,root,[(i,) for i in ks],0)+zero
    mix=matrix_to_cx(compressed_mask_rows(field,mask,degree),3*m)
    low=tuple(range(m));flip=[(17,(i,),None,None) for i in low]
    a=guarded_echo(n,root,[(i,3*m+i) for i in range(m)],m)
    b=guarded_echo(n,root+low,[(m+i,3*m+i) for i in range(m-1)],2*m-1)
    b+=guarded_echo(n,root+low,[(2*m-1,4*m-1)],m)
    return mix+zero+a+flip+b+flip+zero+mix[::-1]
