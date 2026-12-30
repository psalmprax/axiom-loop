from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"research"/"partial-shtuka-bridge"))
from extension_fields import Field
from arithmetic_models import identity
from representation_models import intertwiners, exhaustive_intertwiners
from linear_discovery import hom_basis, invariant_lines, nullspace


def test_hom():
    for F in (Field(2,(0,1)),Field(3,(0,1)),Field(2,(1,1,1))):
        I=identity(F,2)
        A=((F.one,F.one),(F.zero,F.one))
        for left,right in (([I],[I]),([A],[A]),([A],[I])):
            basis=hom_basis(F,left,right)
            assert F.q**len(basis)==len(list(exhaustive_intertwiners(F,left,right)))
            assert set(intertwiners(F,left,right))==set(exhaustive_intertwiners(F,left,right))
        assert len(list(invariant_lines(F,[A])))==1
        assert len(nullspace(F,[],4))==4
