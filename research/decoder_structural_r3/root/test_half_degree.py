import numpy as np
from half_degree import mk,half,direct,half_syl,ev,Work,EXP
def test_sylvester_polynomial_identity():
    rng=np.random.default_rng(20261231145574)
    for w in range(1,36):
        xs=rng.choice(EXP,w,replace=False);e=rng.integers(1,4096,w)
        n,d=mk(xs,e)
        a,_=half(n,d);b,_=direct(n,d);c,_=half_syl(n,d)
        assert a==b==c
        assert [ev(a,int(x))for x in xs]==list(e)
def test_repeated_roots_refused():
    for method in (half,half_syl):
        try:method([1],[1,0,1])
        except AssertionError:pass
        else:raise AssertionError('nonsquarefree residue admitted')
