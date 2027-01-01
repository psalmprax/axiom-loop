"""Frozen structural holdout for R4. Expected labels are construction-based.

No optimizer or semantic implementation participates in fixture generation.
"""
import random
from fractions import Fraction
from .semantic import _const as C,_var as V,_bin as B,_pow as P

SEED=20261231124041
def generate():
    rng=random.Random(SEED);rows=[]
    x,y=V("x"),V("y")
    def add(name,a,b,label,*,vars=None,ad=None,bd=None,domain="rational",constraints=None):
        rows.append({"case":name,"left":a,"right":b,"expected":label,"bindings":vars or [["x","a"]],
                     "left_domain":ad,"right_domain":bd,"domain":domain,"constraints":constraints or []})
    def same(f):return B("div",f,f)
    for i in range(24):
        # Disclosed family with unseen integer coefficients.
        p,q,r=[rng.randrange(1,13)for _ in range(3)]
        f=B("add",B("add",B("mul",C(p),P(x,4)),B("mul",C(q),P(x,2))),C(r))
        add(f"even-{i}",same(f),C(1),"EXACT_EQUIVALENT")
        a,b=rng.randrange(-4,5),rng.randrange(-4,5);w=rng.randrange(1,7)
        # Exact strictly positive coupled quadratic: w(x+y+a)^2+(y+b)^2+c.
        f=B("add",B("add",B("mul",C(w),P(B("add",B("add",x,y),C(a)),2)),P(B("add",y,C(b)),2)),C(r))
        add(f"quadratic-{i}",same(f),C(1),"EXACT_EQUIVALENT",vars=[["x","a"],["y","b"]])
        d=rng.choice([2,3,5,6,7,10,11,13,14,15,17,19,21,22,23])
        f=B("sub",P(x,2),C(d))
        add(f"irrational-root-{i}",same(f),C(1),"EXACT_EQUIVALENT")
        # No rational zeros in f, but true pole at t remains in the domain.
        t=rng.randrange(-4,5);h=B("sub",x,C(t));g=B("mul",f,h)
        add(f"mixed-guard-{i}",same(g),same(h),"EXACT_EQUIVALENT")
        add(f"true-hole-{i}",same(g),C(1),"NOT_EQUIVALENT_IN_CONTRACT")
        add(f"explicit-entailment-{i}",same(h),C(1),"EXACT_EQUIVALENT",bd=[P(h,2)])
        add(f"explicit-wrong-domain-{i}",same(h),C(1),"NOT_EQUIVALENT_IN_CONTRACT",bd=[B("sub",x,C(t+1))])
    for i in range(12):
        # Multivariate nonvanishing beyond the bounded proof families: x²+y³+large
        # can have rational zeros but the bounded grid lacks a witness. Do not
        # assume global positivity based on positive sampled values.
        # y root at -10 and x=0: f=x²+y+10. Linear factor, pole off grid.
        f=B("add",B("add",P(x,2),y),C(10+i))
        add(f"off-grid-pole-{i}",same(f),C(1),"UNRESOLVED",vars=[["x","a"],["y","b"]])
        # Domain symbolic, not declared Q: never discard Q-specific guards.
        f=B("sub",P(x,2),C(2+i*2))
        if i in (0,2,4,5,6,8,9,10,11): # some may square; use fixed nonsquare instead
            f=B("sub",P(x,2),C(2+4*i))
        # guaranteed nonsquare prime or 2×square.
        f=B("sub",P(x,2),C(2*(i+1)**2))
        add(f"symbolic-keep-{i}",same(f),C(1),"UNRESOLVED",domain="symbolic")
        h=B("sub",x,C(i%4))
        add(f"opaque-context-{i}",same(h),C(1),"UNRESOLVED",constraints=["x is nonzero"])
        # Semidefinite square with true null set; positive-looking near most points.
        f=P(B("add",x,y),2)
        add(f"semidefinite-hole-{i}",same(f),C(1),"NOT_EQUIVALENT_IN_CONTRACT",vars=[["x","a"],["y","b"]])
    for i in range(4):
        # Explicit domain conditions must be supported nonzero polynomials.
        bad=[C(0),{"op":"sin","arg":x},B("div",C(1),x),P(x,13)][i]
        add(f"invalid-domain-{i}",C(1),C(1),"UNRESOLVED",bd=[bad])
    return {"schema":"axiom-nexus/r4-semantic-holdout-1","seed":SEED,"cases":rows}
