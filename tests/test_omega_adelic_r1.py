from axiom_loop.research.omega_adelic import certify_mixed,compile_frobenius_multiply,recover_support
import pytest
def test_connected():
    n=12;a=[('H',i) for i in range(n)]+[('T',0)];m=[('CZ',i,i+1) for i in range(n-1)]
    s=a+m+a;b=a+m[::-1]+a
    p=certify_mixed(n,s,b)
    assert p['modulus_product']>p['difference_bound']
    with pytest.raises(ValueError):certify_mixed(n,s,b+[('T',0)])
def test_fused_and_support():
    r=compile_frobenius_multiply(4179,3)
    assert r['certificate']['ccx']==r['baseline_certificate']['ccx']==42
    assert r['certificate']['cx']<r['baseline_certificate']['cx']
    assert recover_support(11,[2,1,7,0],2)['certificate']['weight']==2
