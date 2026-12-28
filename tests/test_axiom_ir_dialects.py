import copy
from itertools import product

import pytest

from axiom_loop.ir.dialects import (
    Symplectic,
    TensorNetwork,
    check_path,
    compile_network,
)
from axiom_loop.quantum.model import Circuit
from axiom_loop.quantum.verify import evaluate


def test_boolean_extraction_and_mutations():
    tensor = TensorNetwork(
        (3, 2, 1), tuple((1 << i, 1 << j, 1) for i, j in product(range(3), range(2)))
    )
    path, plan = compile_network(tensor, 512)
    assert plan["metrics"]["toffoli"] == 1
    circuit = Circuit(tuple(range(6)), (), tuple(map(tuple, plan["stream"])))
    for p in range(64):
        got, clean, phase = evaluate(circuit, p)
        expected = p ^ ((((p & 7).bit_count() & (p >> 3 & 3).bit_count()) & 1) << 5)
        assert sum(b << i for i, b in got) == expected and not clean and not phase
    changed = copy.deepcopy(path)
    changed["proof"][0]["insert"] = ()
    with pytest.raises(ValueError):
        check_path(tensor, changed)
    assert compile_network(tensor, 1)[0]["status"] == "LIMIT"


def test_invalid_types_and_symplectic_action():
    with pytest.raises(ValueError):
        TensorNetwork((1, 2, 2), ((2, 1, 1),))
    with pytest.raises(ValueError):
        Symplectic((1, 1), (1, 2))
    with pytest.raises(ValueError):
        Symplectic.from_cx(3, [["H", 0, 1]])
    assert Symplectic.from_cx(2, [["CX", 0, 1]]) == Symplectic((3, 2), (1, 3))
