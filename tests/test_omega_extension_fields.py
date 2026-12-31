from pathlib import Path
import sys
from itertools import product

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"research"/"partial-shtuka-bridge"))
from extension_fields import Field, gl_order, type_a_roots, verify_hecke


def test_extensions():
    for p,f in [(2,(1,1,1)),(2,(1,1,0,1)),(3,(1,0,1))]:
        F=Field(p,f)
        elements=list(product(range(p),repeat=F.n))
        for a in elements:
            assert F.power(a,F.q)==a
            if a!=F.zero:
                assert F.mul(a,F.inverse(a))==F.one
            for b,c in product(elements,repeat=2):
                assert F.mul(a,F.add(b,c))==F.add(F.mul(a,b),F.mul(a,c))
                assert F.mul(F.mul(a,b),c)==F.mul(a,F.mul(b,c))


def test_structural_hecke():
    for n,q in product(range(2,6),(2,3,4,8,9)):
        verify_hecke(n,q)
    assert gl_order(2,4)==180
    assert len(type_a_roots(5))==20
