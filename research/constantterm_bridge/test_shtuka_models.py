import itertools
from fractions import Fraction
from math import factorial
import random

import unittest

raises = unittest.TestCase().assertRaisesRegex
raises_type = unittest.TestCase().assertRaises
from shtuka_models import *


def randmat(R,n,rng):
    while True:
        A=tuple(tuple(R.e(rng.randrange(R.m),rng.randrange(R.m)) for j in range(n)) for i in range(n))
        try: invmat(R,A)
        except ValueError: continue
        return A


def test_integral_lang():
    cells=0
    rng=random.Random(920)
    for p,t,u in [(2,1,1),(3,0,1),(5,0,2),(7,0,1),(11,0,1)]:
        for exponent in range(1,5):
            R=Quadratic(p,exponent,t,u)
            for n in range(1,5):
                for _ in range(8):
                    H=randmat(R,n,rng)
                    A=mm(R,H,invmat(R,sig(R,H)))
                    G=lang_gauge(R,A)
                    # Independent check: compare with generating gauge and
                    # demand base-ring entries, not simply matrix equality.
                    C=mm(R,invmat(R,H),G)
                    assert all(x[1]==0 for row in C for x in row)
                    assert mm(R,G,invmat(R,G))==eye(R,n)
                    if exponent>1:
                        F=R.reduce(exponent-1)
                        red=lambda M: tuple(tuple(F.e(*x) for x in row) for row in M)
                        assert mm(F,red(A),sig(F,red(G)))==red(G)
                    if n<=2:
                        B=randmat(R,2,rng)
                        BA=mm(R,B,invmat(R,sig(R,B)))
                        T=tensor(R,G,B)
                        AA=tensor(R,A,BA)
                        assert mm(R,AA,sig(R,T))==T
                        TT=lang_gauge(R,AA)
                        D=mm(R,invmat(R,T),TT)
                        assert all(x[1]==0 for row in D for x in row)
                    cells+=1
                # Deliberately break cocycle. Non-invertible matrix is a
                # stronger negative than mere phase/tensor mismatch.
                bad=tuple(tuple(R.zero for _ in range(n)) for _ in range(n))
                with raises(ValueError,"cocycle"):lang_gauge(R,bad)
    assert cells==640
    return {"gauge_cases":cells,"reduction_cases":480,"tensor_cases":320,"zero_cocycle_rejections":80}


def test_rank_one_exhaustive():
    R=Quadratic(2,3,1,1)
    elems=[R.e(x,y) for x in range(R.m) for y in range(R.m)]
    # Independent exhaustive preimage map of Lang units.
    images={R.mul(x,R.inv(R.sigma(x))) for x in elems if R.unit(x)}
    got=set()
    for a in elems:
        if R.mul(a,R.sigma(a))==R.one:
            assert lang_gauge(R,((a,),))
            got.add(a)
        else:
            with raises_type(ValueError):lang_gauge(R,((a,),))
    assert got==images and len(got)==12
    return {"rank_one_exhaustive":len(elems),"admitted":len(got),"refused":len(elems)-len(got)}


def test_elliptic_points():
    checked=0
    for p,t,u in [(5,0,2),(7,0,1),(11,0,1),(13,0,2),(17,0,3)]:
        R=Quadratic(p,1,t,u)
        for a,b in itertools.product(range(p),repeat=2):
            if (4*a**3+27*b*b)%p==0:continue
            n=curve_prime_count(p,a,b)
            assert curve_count(R,a,b)==zeta_recurrence(p,n,2)
            assert abs(p+1-n)**2<=4*p
            checked+=1
    assert checked==sum(p*p-p for p in (5,7,11,13,17))
    R=Quadratic(5,1,0,2)
    with raises_type(ValueError):curve_count(R,0,0)
    return {"smooth_curves":checked,"singular_refusals":1}


def test_pd():
    rng=random.Random(831)
    for _ in range(150):
        A=tuple([0]+[rng.randint(-5,5) for _ in range(4)])
        B=tuple([0]+[rng.randint(-5,5) for _ in range(4)])
        assert pd_eval(pd_mul(A,B))==qmul(pd_eval(A),pd_eval(B))
        for n in range(6):
            expected=(Fraction(1),)
            for j in range(n):expected=qmul(expected,pd_eval(A))
            expected=polytrim(tuple(v/factorial(n) for v in expected))
            assert pd_eval(pd_gamma(A,n))==expected
            s=[0]*(4*n+1)
            for k in range(n+1):
                for j,v in enumerate(pd_mul(pd_gamma(A,k),pd_gamma(B,n-k))):s[j]+=v
            assert polytrim(s)==polytrim(pd_gamma(tuple(a+b for a,b in zip(A,B)),n))
    with raises_type(ValueError):pd_gamma((1,2),2)
    return {"independent_mul_checks":150,"gamma_oracle_checks":900,"gamma_addition_checks":900,"outside_ideal_refusals":1}


def test_period_ring_laws():
    rng=random.Random(63)
    for p in (2,3,5,7,11,13):
        for _ in range(120):
            A={(i,j):Fraction(rng.randint(-9,9),rng.randint(1,5)) for i,j in itertools.product(range(-3,4),range(5))}
            A={k:v for k,v in A.items() if v}
            B={(i,j):Fraction(rng.randint(-4,4),rng.randint(1,5)) for i,j in itertools.product(range(-1,2),range(3))}
            B={k:v for k,v in B.items() if v}
            a,c=rng.choice((-2,-1,1,2)),rng.choice((-2,-1,1,2))
            b,d=rng.randint(-3,3),rng.randint(-3,3)
            assert phi(la_mul(A,B),p)==la_mul(phi(A,p),phi(B,p))
            assert mono(phi(A,p))==scale(phi(mono(A),p),p)
            assert mono(anti(A))==A
            assert not mono(A) if all(j==0 for i,j in A) else bool(mono(A))
            assert act(act(A,c,d),a,b)==act(A,a*c,b+a*d)
            assert act(phi(A,p),a,b)==phi(act(A,a,b),p)
            assert act(mono(A),a,b)==mono(act(A,a,b))
            assert act(act(A,a,b),Fraction(1,a),Fraction(-b,a))==A
    # In characteristic p, derivation has a nonconstant kernel and isn't
    # surjective, so it cannot substitute for Fontaine's char-zero statement.
    for p in (2,3,5,7):
        d = lambda A: {k-1:(k*v)%p for k,v in A.items() if k and (k*v)%p}
        assert d({p:1})=={}  # L^p is in the characteristic-p kernel
        assert all(p-1 not in d({k:1}) for k in range(1,2*p+1))
    return {"period_polynomial_cases":720,"law_checks":720*8,"char_p_counterexamples":8}


def test_nonunit_and_bad_frobenius():
    for R in [Quadratic(2,3,1,1),Quadratic(5,3,0,2)]:
        with raises_type(ValueError):R.inv(R.e(R.p))
        a=R.e(1,R.p)
        assert R.unit(a) and R.mul(a,R.sigma(a))!=R.one
        with raises_type(ValueError):lang_gauge(R,((a,),))
    return {"nonunit_refusals":2,"unit_cocycle_refusals":2}

def test_point_graph_and_frobenius():
    checks=0;graphs=0;fixed=0
    for p,t,u in [(5,0,2),(7,0,1),(11,0,1)]:
        R=Quadratic(p,1,t,u)
        for a,b in [(-1,0),(1,1),(0,1)]:
            P=curve_points(R,a,b)
            S=set(P)
            assert sum(frob_point(R,x)==x for x in P)==curve_prime_count(p,a,b)
            fixed+=1
            for x in P:
                if x is None:continue
                for scalar in (R.one,R.e(0,1),R.e(1,1)):
                    v=tuple(R.mul(scalar,y) for y in graph_coordinates(R,x))
                    assert recover_graph(R,a,b,v)==x
                    bad=v[:2]+(R.add(v[2],R.one),)+v[3:]
                    with raises_type(ValueError):recover_graph(R,a,b,bad)
                    graphs+=1
                for y in P:
                    z=point_add(R,a,x,y)
                    assert z in S
                    assert point_add(R,a,y,x)==z
                    assert frob_point(R,z)==point_add(R,a,frob_point(R,x),frob_point(R,y))
                    checks+=1
    assert checks>10000
    return {"graph_recovers":graphs,"malformed_graph_rejections":graphs,"addition_frobenius_pairs":checks,"fixed_point_counts":fixed}


if __name__=="__main__":
    import json
    results={}
    for name,value in sorted(globals().copy().items()):
        if name.startswith("test_") and callable(value):
            results[name]=value()
    print(json.dumps(results,sort_keys=True))
