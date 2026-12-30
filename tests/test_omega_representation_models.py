from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"research"/"partial-shtuka-bridge"))
from extension_fields import Field
from arithmetic_models import identity
from representation_models import rank, intertwiners, weil_deligne_check, descent_check, cohomology_dimension, tensor_transfer


def test_representation_models():
    F=Field(3,(0,1))
    z,o,t=(0,),(1,),(2,)
    I=identity(F,2)
    A=((o,z),(z,t))
    N=((z,o),(z,z))
    assert rank(F,N)==1
    assert len(list(intertwiners(F,[A],[A])))==9
    assert weil_deligne_check(F,A,N,2)
    assert not weil_deligne_check(F,I,N,2)
    assert tensor_transfer(F,[I],[I])==(identity(F,4),)
    assert cohomology_dimension(F,((o,),(z,)),((z,z),))==1


def test_descent():
    F=Field(2,(1,1,1))
    assert descent_check(F,(((0,1),),))
    assert descent_check(F,identity(F,2))
