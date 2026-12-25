"""Whole-circuit discovery in the commuting quadratic-update subdomain.

Can recognize a complicated source with clean ancilla compute/uncompute,
arbitrary controls, and intermediate phases, provided its *final* map is an
XOR of degree <=2 functions of unchanged input wires. Compiler and verifier
are separate; reject outside the domain rather than guessing.
"""
from apedp_dyn.quantum_invariants import discover,Unsupported
from axiom_gtc.gf2_quadratic import decompose,joint_decompose
from scientia_x.quantum_basis import frontier
from .model import Circuit,objective

def ids(m):return [i for i in range(m.bit_length()) if m>>i&1]

def simplify(c):
    # Conventional baseline, adjacent self-inverse cancellation; no clean-wire assumptions.
    out=[]
    for g in c.gates:
        if out and g==out[-1]:out.pop()
        else:out.append(g)
    return Circuit(c.wires,c.clean,tuple(out))

def discovery(c):
    inv=discover(c.wires,c.clean,c.gates)
    if set(inv.zero_wires)!=set(c.clean):raise Unsupported("reference scratch not restored")
    targets=tuple(w for w,p in inv.deltas if p)
    ti={inv.logical.index(w) for w in targets}
    targetmask=sum(1<<j for j in ti)
    if any(m.bit_count()>2 or m&targetmask for _,p in inv.deltas for m in p):
        raise Unsupported("noncommuting or high-degree update")
    if any(m.bit_count()>3 for m in inv.phase):
        raise Unsupported("phase degree")
    return inv,targets

def parity_gates(a,b,logical):
    """Synthesize independent parity rows by elementary CNOTs, no ancilla."""
    # Choose pivots of nonsingular 2x2 minor.
    piv=next(((i,j) for i in ids(a) for j in ids(b)
         if i!=j and not ((a>>j&1) and (b>>i&1))),None)
    if piv is None:raise ArithmeticError("dependent controls")
    i,j=piv
    # construct row transform from identity using only involved controls
    qs=sorted(set(ids(a|b)));row={k:1<<k for k in qs};row[i]=a;row[j]=b
    undo=[]
    for k in qs:
        t=next((x for x in qs if x>=k and row[x]>>k&1),None)
        if t is None:raise ArithmeticError("singular control frame")
        if t!=k:
            row[t],row[k]=row[k],row[t];undo.append(('SWAP',logical[t],logical[k]))
        for x in qs:
            if x!=k and row[x]>>k&1:
                row[x]^=row[k];undo.append(('CX',logical[k],logical[x]))
    if any(row[k]!=1<<k for k in qs):raise ArithmeticError("bad parity frame")
    return tuple(reversed(undo)),logical[i],logical[j]

def compile_update(c,inv,targets,path=(),*,method='rank',pivot=0):
    logical=inv.logical;delta=dict(inv.deltas);out=[]
    for m in sorted(inv.phase):
        q=tuple(logical[j] for j in ids(m))
        out.append((('NEG','Z','CZ','CCZ')[len(q)],*q))
    for i,j in path:
        a,b=targets[i],targets[j];out.append(('CX',a,b));delta[b]=delta[b]^delta[a]
    if method=='joint' and targets:
        products,linear,_=joint_decompose([delta[w] for w in targets],len(logical),pivot=pivot)
        for a,b,ts in products:
            prep,i,j=parity_gates(a,b,logical)
            target=targets[ts[0]]
            fan=[('CX',target,targets[t]) for t in ts[1:]]
            out.extend(fan);out.extend(prep);out.append(('CCX',i,j,target))
            out.extend(reversed(prep));out.extend(reversed(fan))
        for w,lin in zip(targets,linear):
            for m in lin:out.append(('CX',logical[m.bit_length()-1],w) if m else ('X',w))
    for w in (() if method=='joint' else targets):
        p=delta[w]
        if method=='rank':
            terms,linear,_=decompose(p,len(logical),pivot=pivot)
        elif method=='monomial':
            terms=tuple((1<<ids(m)[0],1<<ids(m)[1]) for m in sorted(p) if m.bit_count()==2)
            linear=tuple(m for m in sorted(p) if m.bit_count()<2)
        else:raise ValueError(method)
        for a,b in terms:
            prep,i,j=parity_gates(a,b,logical)
            out.extend(prep);out.append(('CCX',i,j,w));out.extend(reversed(prep))
        for m in linear:
            out.append(('CX',logical[m.bit_length()-1],w) if m else ('X',w))
    for i,j in reversed(path):out.append(('CX',targets[i],targets[j]))
    return simplify(Circuit(tuple(logical),(),tuple(out)))

def paths(c,*,limit,seed,transfer=()):
    inv,targets=discovery(c)
    if not targets:return inv,targets,[((),'identity')]
    return inv,targets,list(frontier(len(targets),limit,seed,transfer=transfer))
