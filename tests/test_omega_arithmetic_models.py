from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"research"/"partial-shtuka-bridge"))
from extension_fields import Field
from arithmetic_models import (gl, identity, matmul, matinv, frobenius, tensor,
    check_representation, local_mul, witt_prime_field_add, witt_prime_field_mul,
    euler_factor, dual_gl_root_datum)


def test_extension_groups():
    F=Field(2,(1,1,1))
    G=list(gl(F,2))
    assert len(G)==180
    for a in G:
        assert matmul(F,a,matinv(F,a))==identity(F,2)
        assert frobenius(F,frobenius(F,a))==a
        assert matmul(F,tensor(F,a,a),tensor(F,matinv(F,a),matinv(F,a)))==identity(F,4)


def test_frobenius_representation():
    F=Field(2,(1,1))
    G=list(gl(F,2))
    assert check_representation(F,G,lambda a,b:matmul(F,a,b),lambda a:frobenius(F,a))


def test_arithmetic():
    assert local_mul((1,1,0),(1,1,0),2,3)==(1,0,1)
    assert witt_prime_field_add(7,1,2,3)==0
    assert witt_prime_field_mul(3,3,2,3)==1
    assert euler_factor(((2,1),(0,3)))==(1,-5,6)
    assert euler_factor(((0,-1),(1,0)))==(1,0,1)
    assert len(dual_gl_root_datum(4)["roots"])==12
