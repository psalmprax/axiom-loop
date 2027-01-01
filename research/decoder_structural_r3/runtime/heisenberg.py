"""Exact bounded observable-first runtime, using Pauli conjugation in Q(ω).

For a request of Pauli observables on U|0>, propagate U† P U backwards.
No state preparation, measurement, adaptive gates or arbitrary amplitudes are
accepted. The full forward GTC simulator remains the fallback. No truncation.
"""
from collections import defaultdict
from itertools import product
from axiom_gtc.exact_frame_simulator import Cyclo,CONE,CZERO
ARITY={"H":1,"S":1,"SDG":1,"X":1,"Y":1,"Z":1,"CX":2,"CNOT":2,"CZ":2,"SWAP":2,"T":1,"TDG":1,"CCZ":3,"CCX":3}
NONLINEAR={"T","TDG","CCZ","CCX"}
MAX_TERMS=65536
MAX_WORK=1000000
MAX_BITS=32768
MAX_N=256
MAX_GATES=4096
MAX_QUERIES=1024
I=Cyclo((0,0,1,0))
NEG_I=-I
W=Cyclo((0,1,0,0))
WD=Cyclo((0,0,0,-1))

def bit(v,q):return (v>>q)&1

def swap(v,q,t):
    return v ^ (((1<<q)|(1<<t)) if bit(v,q)!=bit(v,t) else 0)

def add(d,key,c):
    if c==CZERO:return
    q=d.get(key,CZERO)+c
    if q==CZERO:d.pop(key,None)
    else:d[key]=q

def cliff(op,w,x,z):
    q=w[0];a=bit(x,q);b=bit(z,q);c=CONE
    if op=="H":
        if a!=b:x^=1<<q;z^=1<<q
        if a and b:c=-CONE
    elif op=="S" or op=="SDG":
        if a:z^=1<<q;c=NEG_I if op=="S" else I
    elif op=="X":
        if b:c=-CONE
    elif op=="Z":
        if a:c=-CONE
    elif op=="Y":
        if a!=b:c=-CONE
    elif op=="CX" or op=="CNOT":
        t=w[1]
        if a:x^=1<<t
        if bit(z,t):z^=1<<q
    elif op=="CZ":
        t=w[1];aa=bit(x,t)
        if a:z^=1<<t
        if aa:z^=1<<q
        if a and aa:c=-CONE
    elif op=="SWAP":
        x=swap(x,q,w[1]);z=swap(z,q,w[1])
    else:raise ValueError("not a Clifford gate")
    return x,z,c

def ccz(w,x,z):
    a=sum(bit(x,q)<<i for i,q in enumerate(w))
    # CCZ is diagonal. If no shifted input, P commutes exactly.
    if not a:return [(x,z,CONE)],False
    # U† X^x Z^z U = X^x Z^z diag((-1)^[f(b) xor f(b+x)]).
    # Walsh expansion over three local bits; integer numerator, denominator 8.
    vals=[-1 if ((b==7)^((b^a)==7)) else 1 for b in range(8)]
    terms=[]
    for s in range(8):
        k=sum(v*(-1 if (s&b).bit_count()&1 else 1) for b,v in enumerate(vals))
        if k:
            zz=z^sum(1<<q for i,q in enumerate(w) if s>>i&1)
            terms.append((x,zz,Cyclo((k,0,0,0),3)))
    return terms,True

def conjugate(g,x,z):
    op,*w=g;q=w[0]
    if op=="T" or op=="TDG":
        if not bit(x,q):return [(x,z,CONE)],False
        # exact two-point Fourier expansion of ω^(±(2b−1)).
        a=(W+WD).dyadic(1);b=(WD-W).dyadic(1)
        if op=="TDG":b=-b
        return [(x,z,a),(x,z^(1<<q),b)],True
    if op=="CCZ":return ccz(w,x,z)
    if op=="CCX":
        u,v,c=cliff("H",[w[2]],x,z)
        terms,expanded=ccz(w,u,v)
        out=[]
        for a,b,coef in terms:
            j,k,d=cliff("H",[w[2]],a,b);out.append((j,k,c*coef*d))
        return out,expanded
    return [cliff(op,w,x,z)],False

def validate(n,gates,queries):
    if type(n)is not int or not 1<=n<=MAX_N:raise ValueError("width")
    if not isinstance(gates,(tuple,list))or not isinstance(queries,(tuple,list))or len(gates)>MAX_GATES or len(queries)>MAX_QUERIES or not queries:raise ValueError("request budget")
    for g in gates:
        if not isinstance(g,(tuple,list))or not g or type(g[0])is not str or g[0]not in ARITY or len(g)!=ARITY[g[0]]+1:raise ValueError("unsupported operation")
        if any(type(q)is not int or not 0<=q<n for q in g[1:])or len(set(g[1:]))!=len(g)-1:raise ValueError("invalid wire")
    for query in queries:
        if not isinstance(query,(tuple,list))or len(query)!=2:raise ValueError("invalid observable row")
        x,z=query
        if type(x)is not int or type(z)is not int or not 0<=x<1<<n or not 0<=z<1<<n:raise ValueError("invalid Pauli observable")

def phase(x,z):return (CONE,I,-CONE,NEG_I)[(x&z).bit_count()&3]

def evaluate_one(n,gates,query,*,term_budget=MAX_TERMS,work_budget=MAX_WORK):
    validate(n,gates,[query])
    if type(term_budget)is not int or not 1<=term_budget<=MAX_TERMS or type(work_budget)is not int or not 1<=work_budget<=MAX_WORK:raise ValueError("operator limits")
    # A dictionary of exact coefficients for X^xZ^z; absorb i^p in c.
    x,z=query;terms={(x,z):phase(x,z)}
    visits=expanded=commuting=peak=0;peak=1
    for g in reversed(gates):
        nxt={}
        for (x,z),c in terms.items():
            visits+=1
            if visits>work_budget:raise OverflowError("operator work budget")
            children,active=conjugate(g,x,z)
            if g[0]in NONLINEAR:
                expanded+=int(active);commuting+=int(not active)
            for u,v,d in children:add(nxt,(u,v),c*d)
            if len(nxt)>term_budget:raise OverflowError("operator support budget")
        terms=nxt;peak=max(peak,len(terms))
        if any(c.exp>MAX_BITS or any(abs(z).bit_length()>MAX_BITS for z in c.coeffs)for c in terms.values()):
            raise OverflowError("coefficient budget")
    total=CZERO
    for (x,z),c in terms.items():
        if x==0:total+=c
    if total!=total.conjugate():raise ArithmeticError("non-real Hermitian expectation")
    return total,{"term_visits":visits,"nonlinear_expansions":expanded,"commuting_nonlinear_visits":commuting,"peak_terms":peak}

def preflight(n,gates,queries):
    """Conservative batch upper bound on nonlinear expansions.

    Conjugate exactly until the first branching gate; afterwards use a support
    superset and branch upper bound. No actual nonlinear coefficient expansion
    is performed here. Bound is safe, can be loose. Counts no-truncation fallback.
    """
    cap=MAX_WORK+1
    out=[]
    for x,z in queries:
        branching=False;support=x|z;terms=1;expansions=0
        for g in reversed(gates):
            op,*w=g;gm=sum(1<<q for q in w)
            if not branching:
                if op in ("T","TDG"):active=bool(bit(x,w[0]))
                elif op=="CCZ":active=bool(x&gm)
                elif op=="CCX":active=bool((x & (gm^(1<<w[2]))) or bit(z,w[2]))
                else:active=False
                if op in NONLINEAR:
                    if active:
                        branching=True;terms=2 if op in ("T","TDG")else 4
                        expansions+=1;support=(x|z|gm)
                    # Inactive CCX is also identity after H/CCZ/H.
                else:x,z,_=cliff(op,w,x,z);support=x|z
            elif support&gm:
                # Any nonlinear term touches gate, upper bound at most four
                # terms from CCZ Boolean derivative. T at most two.
                if op in NONLINEAR:
                    expansions=min(cap,expansions+terms)
                    terms=min(cap,terms*(2 if op in ("T","TDG") else 4))
                support|=gm
        out.append(expansions)
    return sum(out)

def evaluate_batch(n,gates,queries,forward_factory,*,term_budget=MAX_TERMS,work_budget=MAX_WORK):
    validate(n,gates,queries)
    if type(term_budget)is not int or not 1<=term_budget<=MAX_TERMS or type(work_budget)is not int or not 1<=work_budget<=MAX_WORK:
        raise ValueError("operator limits")
    forward_nl=sum(g[0]in NONLINEAR for g in gates);upper=preflight(n,gates,queries)
    if upper>=forward_nl:
        s=forward_factory(n).run(gates)
        return [s.pauli_expectation(x,z)for x,z in queries],{"route":"forward","upper_expansions":upper,"forward_nonlinear_updates":forward_nl,"actual_nonlinear_expansions":0,"discarded_nonlinear_work":0}
    out=[];rows=[]
    try:
        for query in queries:
            val,receipt=evaluate_one(n,gates,query,term_budget=term_budget,work_budget=work_budget)
            out.append(val);rows.append(receipt)
    except OverflowError:
        # Atomic fallback; count partial attempts conservatively using preflight upper bound.
        s=forward_factory(n).run(gates)
        return [s.pauli_expectation(x,z)for x,z in queries],{"route":"forward_after_budget","upper_expansions":upper,"forward_nonlinear_updates":forward_nl,"actual_nonlinear_expansions":0,"discarded_nonlinear_work":upper}
    actual=sum(q["nonlinear_expansions"]for q in rows)
    if actual>upper:raise ArithmeticError("preflight unsound")
    return out,{"route":"heisenberg","upper_expansions":upper,"forward_nonlinear_updates":forward_nl,"actual_nonlinear_expansions":actual,
                "discarded_nonlinear_work":0,"term_visits":sum(q["term_visits"] for q in rows),"peak_terms":max(q["peak_terms"] for q in rows)}
