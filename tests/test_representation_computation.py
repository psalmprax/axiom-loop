"""Tensor representations, graph equivalence and equivalent programs (W02, W07, W08, W10, W13, W16)."""
from fractions import Fraction

import numpy as np
import pytest
import sympy as sp

from axiom_loop.domains import nnps
from axiom_loop.representation import graphs, programs, tensors


def test_counts_quoted_in_the_roadmap():
    assert 4096 * 4096 == 16_777_216 and tensors.low_rank_count(4096, 4096, 256) == 2_097_152
    assert tensors.train_count([16] * 8, [16] * 7) == 25_088 and 16 ** 8 // 25_088 == 171_196


def planted(kind, rng):
    if kind == "low rank":
        return rng.standard_normal((120, 6)) @ rng.standard_normal((6, 90))
    if kind == "Kronecker":
        return np.kron(rng.standard_normal((6, 5)), rng.standard_normal((8, 7)))
    if kind == "circulant":
        c = rng.standard_normal(64)
        i = np.arange(64)
        return c[(i[:, None] - i[None, :]) % 64]
    if kind == "sparse":
        return rng.standard_normal((100, 100)) * (rng.random((100, 100)) < 0.03)
    return rng.standard_normal((40, 40))


@pytest.mark.parametrize("kind", ["low rank", "Kronecker", "circulant", "sparse", "dense"])
def test_planted_structure_is_found_and_checked_on_fresh_vectors(kind):
    w = planted(kind, np.random.default_rng(0))
    found = tensors.search(w)
    best, verdict = found[0]
    assert best.name == kind and verdict.status == "measured" and verdict.error < 1e-9
    assert found[-1][0].name == "dense"
    if kind == "dense":
        assert len(found) == 1                      # a generic matrix has no cheaper exact form
    else:
        assert best.multiplications < w.size / 2 and best.parameters < w.size
    x = np.random.default_rng(1).standard_normal(w.shape[1])
    assert np.allclose(best.apply(x), w @ x)


def test_the_plan_is_chosen_by_stopwatch_among_verified_forms():
    rng = np.random.default_rng(5)
    big = rng.standard_normal((1009, 4)) @ rng.standard_normal((4, 1009))
    rows = tensors.plan(big, repeats=5)
    assert rows[0]["form"] == "low rank" and rows[0]["speedup"] > 5 and rows[-1]["form"] == "dense"
    assert [r["seconds"] for r in rows] == sorted(r["seconds"] for r in rows)
    assert {r["form"] for r in rows} == {c.name for c, _ in tensors.search(big)}
    assert all(r["error"] < 1e-9 for r in rows)
    plain = tensors.plan(rng.standard_normal((40, 40)), repeats=5)
    assert [r["form"] for r in plain] == ["dense"] and plain[0]["speedup"] == 1


def test_approximation_is_only_accepted_within_its_measured_error():
    rng = np.random.default_rng(2)
    w = planted("low rank", rng) + 1e-3 * rng.standard_normal((120, 90))
    assert [c.name for c, _ in tensors.search(w)] == ["dense"]
    best, verdict = tensors.search(w, tol=0.01)[0]
    assert best.name == "low rank" and best.detail["rank"] == 6 and 1e-5 < verdict.error <= 0.04
    assert tensors.measure(w, tensors.low_rank(w, 0.5)) > 0.04       # a cruder fit shows a larger error


def test_tensor_train_recovers_planted_ranks():
    rng = np.random.default_rng(3)
    cores = [rng.standard_normal(s) for s in ((1, 4, 2), (2, 5, 2), (2, 6, 2), (2, 3, 1))]
    t = tensors.from_train(cores)
    found = tensors.tensor_train(t)
    assert [c.shape[2] for c in found[:-1]] == [2, 2, 2] and tensors.train_error(t, found).error < 1e-10
    assert sum(c.size for c in found) == tensors.train_count(t.shape, [2, 2, 2]) < t.size
    generic = rng.standard_normal((4, 5, 6, 3))
    exact = tensors.tensor_train(generic)
    assert sum(c.size for c in exact) >= generic.size                              # nothing to gain
    rough = tensors.tensor_train(generic, tol=0.3)
    assert tensors.train_error(generic, rough).error <= 0.3
    assert sum(c.size for c in rough) < sum(c.size for c in exact)                 # cheaper, though not below dense


def product(terms):
    out = terms[0]
    for term in terms[1:]:
        out = graphs.mul(out, term)
    return out


def test_graph_equivalence_exact_and_randomized():
    x = graphs.var("x")
    square = graphs.power(graphs.add(x, graphs.const(1)), 2)
    expanded = graphs.add(graphs.add(graphs.mul(x, x), graphs.mul(graphs.const(2), x)), graphs.const(1))
    assert graphs.equivalent(square, expanded).status == "proved"
    wrong = graphs.equivalent(square, graphs.add(graphs.mul(x, x), graphs.mul(graphs.const(2), x)))
    assert wrong.status == "refuted" and wrong.witness is not None
    assert graphs.equivalent(graphs.mul(graphs.const(Fraction(1, 3)), x), graphs.mul(x, graphs.const(Fraction(2, 6)))).status == "proved"
    factors = [graphs.add(graphs.var(f"v{i}"), graphs.const(i + 1)) for i in range(40)]
    forward, backward = product(factors), product(factors[::-1])       # 2**40 terms when expanded
    big = graphs.equivalent(forward, backward)
    assert big.status == "bounded" and big.error < 1e-100
    changed = product(factors[:-1] + [graphs.add(graphs.var("v39"), graphs.const(41))])
    assert graphs.equivalent(forward, changed).status == "refuted"
    # A difference that is a multiple of one prime is invisible modulo that prime, so several are used.
    hidden = graphs.add(forward, graphs.mul(graphs.const(graphs.PRIMES[0]), x))
    assert graphs.evaluate(forward, {**{f"v{i}": 3 for i in range(40)}, "x": 5}, graphs.PRIMES[0]) == \
        graphs.evaluate(hidden, {**{f"v{i}": 3 for i in range(40)}, "x": 5}, graphs.PRIMES[0])
    assert graphs.equivalent(forward, hidden).status == "refuted"
    with pytest.raises(ValueError):
        graphs.power(x, -1)


def test_a_cheaper_form_of_a_polynomial_is_kept_only_when_it_is_the_same_polynomial():
    x, y, z, w = (graphs.var(name) for name in "xyzw")
    square = graphs.add(graphs.add(graphs.mul(x, x), graphs.mul(graphs.const(2), x)), graphs.const(1))
    best, before, after, verdict = graphs.reduce_arithmetic(square)
    assert (before, after) == (2, 1) and verdict.status == "proved"
    assert graphs.equivalent(best, square).status == "proved"
    shared = graphs.add(graphs.add(graphs.mul(x, y), graphs.mul(x, z)), graphs.mul(x, w))
    assert graphs.reduce_arithmetic(shared)[1:3] == (3, 1)                 # x (y + z + w)
    terms = [graphs.mul(graphs.const(c), graphs.power(x, k)) for c, k in ((3, 4), (-2, 3), (5, 2), (7, 1))]
    quartic = graphs.add(graphs.add(graphs.add(graphs.add(terms[0], terms[1]), terms[2]), terms[3]), graphs.const(-1))
    nested, before, after, _ = graphs.reduce_arithmetic(quartic)
    assert (before, after) == (9, 4) and graphs.equivalent(nested, quartic).status == "proved"
    product = graphs.mul(x, y)
    same, before, after, verdict = graphs.reduce_arithmetic(product)
    assert same is product and before == after == 1 and "unchanged" in verdict.scope
    assert [graphs.multiplications(graphs.power(x, k)) for k in (0, 1, 2, 3, 4, 15)] == [0, 0, 1, 2, 2, 6]
    assert graphs.multiplications(graphs.add(graphs.mul(product, product), product)) == 2      # a shared node counts once
    assert graphs.multiplications(graphs.mul(graphs.const(-1), x)) == 0


def test_rational_expressions_are_compared_together_with_where_they_are_defined():
    x = sp.Symbol("x")
    verdict, needs_a, needs_b = graphs.rational_identity((x ** 2 - 1) / (x - 1), x + 1)
    assert verdict.status == "proved" and "not defined at the same points" in verdict.scope
    assert needs_a == [x - 1] and needs_b == []
    verdict, needs_a, needs_b = graphs.rational_identity(1 / (1 + 1 / x), x / (x + 1))
    assert verdict.status == "proved" and x in needs_a and needs_b == [x + 1]
    verdict, needs_a, needs_b = graphs.rational_identity(1 / x + 1 / x, 2 / x)
    assert verdict.status == "proved" and "not defined" not in verdict.scope and needs_a == needs_b == [x]
    verdict, _, _ = graphs.rational_identity((x + 1) / (x - 1), (x - 1) / (x + 1))
    assert verdict.status == "refuted" and verdict.witness
    with pytest.raises(TypeError):
        graphs.rational_identity("1/x", "1/x")


def test_cheapest_order_of_a_matrix_chain_and_equality_of_orders():
    assert graphs.best_chain([10, 30, 5, 60]) == (4500, ((0, 1), 2))
    cost, order = graphs.best_chain([4096, 256, 4096, 1])            # W = A B applied to a vector
    assert (cost, order) == (2_097_152, (0, (1, 2)))
    assert graphs.chain_cost([4096, 256, 4096, 1], ((0, 1), 2))[0] == 4096 * 256 * 4096 + 4096 * 4096
    rng = np.random.default_rng(4)
    chain = [rng.integers(-9, 9, size=s) for s in ((3, 5), (5, 2), (2, 4), (4, 3))]
    assert graphs.same_product(chain, ((0, 1), (2, 3)), (0, (1, (2, 3)))).status == "proved"
    floats = [m.astype(float) + 0.1 for m in chain]
    assert graphs.same_product(floats, ((0, 1), (2, 3)), (((0, 1), 2), 3)).status == "measured"


A = "def program_a(x):\n    return x * x + 2 * x + 1\n"
B = "def program_b(x):\n    return (x + 1) ** 2\n"
C = "def program_c(x):\n    return (x + 1) * (x + 1)\n"
D = "def program_d(t):\n    return t * t + 2 * t\n"


def test_polynomial_programs_are_grouped_and_certified():
    assert programs.same(A, B).status == programs.same(B, C).status == "proved"
    assert programs.same(A, D).status == "refuted"
    assert programs.same(B, "def f(t):\n    return (t + 1) ** 2\n").status == "proved"       # names do not matter
    assert programs.classes([A, B, C, D]) == [[0, 1, 2], [3]]
    cert = programs.certificate(A, C)
    assert programs.check_certificate(cert, A, C).status == "proved"
    assert not programs.check_certificate(cert, A, D).ok
    assert not programs.check_certificate(dict(cert, normal_form=[]), A, C).ok
    assert programs.certificate(A, D) is None
    with pytest.raises(ValueError):
        programs.from_source("def f(x):\n    return x / 2\n")
    marker = []
    hostile = "def f(x):\n    return marker.append(1)\n"       # program text is parsed, never run
    for call in (lambda: programs.same(A, hostile), lambda: programs.check_certificate(cert, A, hostile),
                 lambda: programs.check_certificate(cert, hostile, A), lambda: programs.classes([hostile])):
        with pytest.raises(ValueError):
            call()
    assert marker == []


def test_merging_equivalent_list_programs_saves_candidates_at_identical_results():
    result = programs.pruning_benchmark(seed=3, tasks=30, max_len=3)
    assert result["identical_results"] == 30 and result["solved"] > 5
    assert result["reduction"] >= 0.2               # grows with depth; the acceptance run measures depth four
    task = nnps.make_tasks(5, 1)[0]
    shape = programs.landscape(task, max_len=2)
    assert shape["programs"] == 1 + 24 + 576 and shape["behaviours"] < shape["programs"]
    assert shape["trap_behaviours"] <= shape["traps"] and shape["solution_behaviours"] <= 1
    swapped = programs.landscape(nnps.make_tasks(1, 1)[0], max_len=2)       # add1 then rev, or rev then add1
    assert (swapped["solutions"], swapped["solution_behaviours"], swapped["solution_regions"]) == (2, 1, 2)
    joined = programs.landscape(nnps.make_tasks(4, 1)[0], max_len=2)
    assert joined["solutions"] == joined["largest_region"] == 8 and joined["solution_regions"] == 1
    # Most traps are plateaus: with a small price on length only the empty program is still stuck,
    # because the answer needs two operations and neither helps alone.
    tilted = programs.landscape(nnps.make_tasks(1, 1)[0], max_len=2, length_weight=0.01)
    assert swapped["traps"] > 100 and tilted["traps"] == 1 and tilted["solutions"] == 2


def test_agreement_on_examples_is_not_proof():
    names = nnps._import()[0].NAMES
    sort, rev = names.index("sort"), names.index("rev")
    already_sorted = [[1, 2, 3], [0, 5], [2, 2, 7]]
    verdict = programs.agree([sort], [], already_sorted)             # sorting looks like doing nothing here
    assert verdict.status == "examples" and not verdict.at_least("measured") and "does not prove" in verdict.scope
    wider = programs.agree([sort], [], already_sorted + [[3, 1, 2]])
    assert wider.status == "refuted" and wider.witness == [3, 1, 2]
    assert programs.agree([rev, rev], [], [[3, 1, 2], [5, 4]]).status == "examples"      # equal, yet only shown on examples
