"""Bounded exact chart routing and homogeneous end-node value model.

Mathematical derivation inspired by the public Liston/Syed source, Apache-2.0;
no external compiler is executed. Tracks powers of nonzero scale λ modulo the
multiplicative group order. Value covariance is not a phase/width certificate.
"""
from dataclasses import dataclass
from .ff import Field


def power(field,x,p):
    z=1
    while p:
        if p&1:z=field.mul(z,x)
        x=field.mul(x,x);p>>=1
    return z


@dataclass(frozen=True)
class Word:
    f: Field
    value: int
    degree: int

    def __post_init__(self):
        self.f.check(self.value)
        object.__setattr__(self,'degree',self.degree%((1<<self.f.degree)-1))

    def __xor__(self,b):
        if self.f!=b.f or self.degree!=b.degree:raise ValueError('inhomogeneous sum')
        return Word(self.f,self.value^b.value,self.degree)

    def mul(self,b):
        if self.f!=b.f:raise ValueError('field mismatch')
        return Word(self.f,self.f.mul(self.value,b.value),self.degree+b.degree)

    def inv(self):return Word(self.f,power(self.f,self.value,(1<<self.f.degree)-2) if self.value else 0,-self.degree)
    def square(self):return self.mul(self)
    def sqrt(self):return Word(self.f,power(self.f,self.value,1<<(self.f.degree-1)),self.degree*(1<<(self.f.degree-1)))
    def control(self,bit):return self if bit else Word(self.f,0,self.degree)


def select_swap(flag,a,b):
    if a.degree!=b.degree:raise ValueError('inhomogeneous swap')
    return (b,a) if flag else (a,b)


def pass_model(n,d,e,head_coeffs):
    """The public Pass recurrence in word algebra; each head supplies h,m,k."""
    for h,m,k in head_coeffs:
        f=n.f; hh=Word(f,h,0);mm=Word(f,m,0);ki=Word(f,k,0).inv()
        if not k:raise ValueError('zero pass coefficient')
        e=e^mm.mul(n);d=(d^hh.mul(n)).mul(ki);n,d=d,n
    return n,d,e


def seqend_values(field,inputs,scale,coeffs_a,coeffs_b,delta):
    """F1–F10 of the disclosed SeqEnd abstract word recurrence.

    `coeffs_a/b` are independently supplied invariant head multipliers,
    not the original decoder's hidden data. State transitions and covariance
    tags are exact at word level. HMR phase payments and physical allocation
    are intentionally outside this model.
    """
    if not scale:raise ValueError('lambda must be nonzero')
    f=field;w=lambda x:Word(f,x,0);lam=Word(f,scale,1)
    S66,S67,S68,S69=map(w,inputs)
    nA,dA,eA=pass_model(S66.mul(lam),lam,S67.mul(lam),coeffs_a)
    s=nA.value==0;nA,dA=select_swap(s,nA,dA)
    T=nA.inv();a=dA.mul(T);bw=eA.mul(T)
    nB,dB,eB=pass_model(S68.mul(T),T,S69.mul(T),coeffs_b)
    bw=bw.square();dB=dB^bw.mul(nB);eB=eB^a.sqrt().mul(nB)
    n2,d2,e2=dB,nB,eB;n2,d2=select_swap(s,n2,d2)
    c0=n2.value==0;n2,d2=select_swap(c0,n2,d2)
    Ui=n2.inv();v2=d2.mul(Ui);w2=e2.mul(Ui);Cm=(v2.value==0 and w2.value==0)
    p0,p1,q0,q1=a,bw,w2.square(),v2
    q1=q1^p1.control(s);p0,q1=select_swap(s,p0,q1);p1,q0=select_swap(s,p1,q0)
    h=s and Cm;C=Cm^h;p0,p1=select_swap(C,p0,p1)
    d0,d1=q0.mul(Ui),q1.mul(Ui);d0=d0^Ui.control(C);Ui=Ui^d0.control(C)
    Ui=Ui^p1.mul(d1);t1=p0.mul(d1)^p1.mul(d0);t0=p0.mul(d0)
    D0,D1,D2=t0,t1,Ui;D1=D1^D2.control(h);D0=D0^D2.mul(w(delta)).control(h)
    rho=s^C;d0,d1=select_swap(rho,d0,d1);D0,D2=select_swap(rho,D0,D2)
    output=(d0,d1,D0,D1,D2)
    if any(v.degree!=1 for v in output):raise ValueError('scale covariance violated')
    return tuple(v.value for v in output)


def immutable_route(field,lo,hi,coefficient,target):
    """Gauge-free XOR product into target while both original banks are fixed.

    One transient chart predicate; measurement phase repayment valid iff the
    exact same predicate of unchanged inputs is used. Physical costs excluded.
    """
    if not (lo or hi):raise ValueError('zero carry')
    f=not lo
    return target^field.mul(lo,coefficient)^(field.mul(hi,coefficient) if f else 0),int(f)
