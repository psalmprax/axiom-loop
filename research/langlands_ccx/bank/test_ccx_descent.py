"""Independent scoped arithmetic and phase checks (no private native binary)."""
import itertools,random
from frobenius_rank15 import rank15
from shear_groups import cover_forms

class Field:
    def __init__(self,n,mod): self.degree=n;self.mod=mod
    def mul(self,a,b):
        r=0
        while b:
            if b&1:r^=a
            a<<=1
            if a>>self.degree:a^=self.mod
            b>>=1
        return r
    def pow(self,a,k):
        r=1
        while k:
            if k&1:r=self.mul(r,a)
            a=self.mul(a,a);k>>=1
        return r

def test_full_field_and_frobenius_equivariance():
    f=Field(6,67);terms=rank15(f,Field(2,7))
    def eval(a,b):
        r=0
        for x,y,z in terms:
            if (a&x).bit_count() & (b&y).bit_count() &1:r^=z
        return r
    for a,b in itertools.product(range(64),repeat=2):
        c=eval(a,b);assert c==f.mul(a,b)
        assert eval(f.pow(a,4),f.pow(b,4))==f.pow(c,4)
    bad=terms[:-1]
    x,y,z=terms[-1];assert any((a&x).bit_count()&(b&y).bit_count()&1 for a,b in itertools.product(range(64),repeat=2))
    assert len(bad)==14 and z

def test_shared_control_affine_dirty_and_phase():
    rng=random.Random(30131)
    forms=tuple(sorted(set(rng.randrange(1,1<<7) for _ in range(24))))
    form_groups=cover_forms(forms,4)
    assert set().union(*(set(d)for _,d in form_groups))==set(forms)
    assert sum(len(d)for _,d in form_groups)==len(forms)
    for x,sel in itertools.product(range(64),range(2)):
        augmented=x|64
        for basis,d in form_groups:
            a=[sel*((m&augmented).bit_count()&1)for m in basis]
            for m,mask in d.items():
                target=sum(a[i] for i in range(len(a)) if mask>>i&1)&1
                assert target==sel*((m&augmented).bit_count()&1)
            for outcome in range(1<<len(basis)):
                debt=sum(a[i] for i in range(len(a)) if outcome>>i&1)&1
                repay=sum(sel*((m&augmented).bit_count()&1) for i,m in enumerate(basis) if outcome>>i&1)&1
                assert debt==repay

def test_dual_fanout_and_fredkin():
    for ctrl,u,dirty in itertools.product(range(2),range(2),range(16)):
        pivot=dirty&1;v=dirty>>1
        v^=pivot*7;pivot^=ctrl*u;v^=pivot*7
        assert (v<<1|pivot)==dirty^(15*ctrl*u)
    for ctrl,a,b in itertools.product(range(2),repeat=3):
        x,y=a,b;y^=x;x^=ctrl*y;y^=x
        assert (x,y)==((b,a)if ctrl else (a,b))

def test_frobenius_commutator_hoist_exhaustive():
    f=Field(3,11)
    for a,x,y,t,ctrl in itertools.product(range(1,8),range(8),range(8),range(8),range(2)):
        inv=f.pow(a,6)
        def A(s):
            x,y,t=s
            return x^f.mul(a,y)*ctrl,y,t
        def H(s):
            x,y,t=s
            return x,y^f.mul(t,x)*ctrl,t
        def V(s):
            x,y,t=s
            return x,y,t^(inv*ctrl)
        def L(s):
            x,y,t=s
            return x,f.pow(y,4)if ctrl else y,t
        def R(s):
            x,y,t=s
            return f.pow(x,2)if ctrl else x,y,t
        def run(ops):
            s=(x,y,t)
            for op in ops:s=op(s)
            return s
        S=(A,V,H,V,H,A)
        orig=run((*S,L,*S,R))
        hoist=run((A,H,V,H,A,L,A,H,V,H,A,R))
        assert orig==hoist==(f.mul(a,x) if ctrl else x,y,t)
