"""Frozen R5 targeted structural holdout; no semantic result used in construction."""
import random
from .semantic import _const as C,_var as V,_bin as B,_pow as P
SEED=20261231150527
def generate():
    rng=random.Random(SEED);rows=[];x,y,z=V("x"),V("y"),V("z")
    xy=[["x","a"],["y","b"]];xyz=xy+[["z","c"]]
    def sums(*a):
        out=C(0)
        for e in a:out=B("add",out,e)
        return out
    def times(q,e):return B("mul",C(q),e)
    def same(f):return B("div",f,f)
    def add(name,a,b,label,*,vars=None,domain="rational",constraints=None):
        rows.append({"case":name,"left":a,"right":b,"expected":label,"bindings":vars or [["x","a"]],
                     "domain":domain,"constraints":constraints or []})
    for i in range(18):
        # Eisenstein at 2; f=x^4+2a x²+2b x+c>0 by completed-square bound
        # and c≡2 mod4 above R4 integer root enumeration budget.
        a,b=rng.randrange(1,8),rng.randrange(1,7)
        c=4*(300000+rng.randrange(1,100000))+2
        q=sums(P(x,4),times(2*a,P(x,2)),times(2*b,x),C(c))
        add(f"sturm-{i}",same(q),C(1),"EXACT_EQUIVALENT")
        # d≡2 mod3, so x²=d has no rational solution; above R4 root budget.
        d=3*(400000+rng.randrange(1,100000))+2
        g=B("sub",P(x,2),C(d))
        add(f"modular-{i}",same(g),C(1),"EXACT_EQUIVALENT")
        # Monomial-square diagonal dominance; odd exponents defeat R4.
        u,v,w=[rng.randrange(5,12)for _ in range(3)];a,b=rng.randrange(1,4),rng.randrange(1,4)
        s=sums(C(rng.randrange(1,7)),times(u,P(x,4)),times(v,B("mul",P(x,2),P(y,2))),times(w,P(y,4)),times(a,B("mul",P(x,3),y)),times(-b,B("mul",x,P(y,3))))
        add(f"monomial-squares-{i}",same(s),C(1),"EXACT_EQUIVALENT",vars=xy)
        # Exact rational zero outside previous sample grid. Affine in y.
        c=rng.randrange(20,300)
        h=sums(P(x,2),y,C(c))
        add(f"off-grid-hole-{i}",same(h),C(1),"NOT_EQUIVALENT_IN_CONTRACT",vars=xy)
        # R4's truncated 256-point product misses every nonzero x(x-1)
        # when three roles are declared; constructive witness resolves it.
        q2=B("mul",B("mul",x,B("sub",x,C(1))),sums(y,z,C(i+1)))
        add(f"truncated-grid-alias-{i}",q2,C(0),"NOT_EQUIVALENT_IN_CONTRACT",vars=xyz)
        t=rng.randrange(1,5)
        h2=B("sub",x,C(t))
        add(f"mixed-guard-{i}",same(B("mul",g,h2)),same(h2),"EXACT_EQUIVALENT")
    for i in range(12):
        # Large rational root (R4 misses it). No modular nonzero obstruction or
        # Sturm removal can pass. R5 literal witness found by rational root.
        t=1100+rng.randrange(1,300)
        f=B("sub",P(x,2),C(t*t))
        add(f"large-real-rational-root-{i}",same(f),C(1),"NOT_EQUIVALENT_IN_CONTRACT")
        # Same mathematical rational nonzero proof cannot be assumed for
        # symbolic/complex domain; opaque assumptions are not solver predicates.
        f=B("sub",P(x,2),C(3*(400000+i)+2))
        add(f"symbolic-keep-{i}",same(f),C(1),"UNRESOLVED",domain="symbolic")
        h=B("add",B("add",P(x,2),y),C(30+i))
        add(f"opaque-context-{i}",same(h),C(1),"UNRESOLVED",vars=xy,constraints=["domain condition unparsed"])
        # Semidefinite or indefinite quartic with an actual null set.
        f=P(B("sub",P(x,2),y),2)
        add(f"sos-hole-{i}",same(f),C(1),"NOT_EQUIVALENT_IN_CONTRACT",vars=xy)
    # A legitimate R4 proof is preserved; invalid source AST still fails closed.
    add("r4-preserved",same(B("add",P(x,2),C(1))),C(1),"EXACT_EQUIVALENT")
    add("zero-denominator",B("div",C(1),C(0)),C(1),"UNRESOLVED")
    return {"schema":"axiom-nexus/r5-semantic-holdout-1","seed":SEED,"cases":rows}
