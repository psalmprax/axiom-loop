"""Do two computations compute the same function? (workstream W08)

Arithmetic graphs over the rationals are compared exactly by expanding both to a canonical
polynomial. When that would be too large they are compared at random points modulo large
primes, which bounds the chance of a wrong "equal" (Schwartz and Zippel). For chains
of matrix products the same function has many evaluation orders; `best_chain` picks the
cheapest and the equality of orders is checked exactly on integer matrices.
`reduce_arithmetic` looks for a cheaper way to write a polynomial and keeps it only if it is
exactly the same polynomial. `rational_identity` compares expressions with division and
reports where each is defined.
"""
from fractions import Fraction
import random

import numpy as np
import sympy as sp

from .verdict import Verdict

# Mersenne primes. Several, because a difference whose coefficients are all multiples of one
# prime is invisible modulo that prime.
PRIMES = tuple((1 << bits) - 1 for bits in (61, 89, 107, 127))


def var(name):
    return ("x", name)


def const(value):
    return ("c", Fraction(value))


def add(a, b):
    return ("+", a, b)


def sub(a, b):
    return ("-", a, b)


def mul(a, b):
    return ("*", a, b)


def power(a, k):
    if type(k) is not int or k < 0:
        raise ValueError("powers must be nonnegative whole numbers")
    return ("^", a, k)


class TooLarge(Exception):
    pass


def _times(p, q, limit):
    out = {}
    for m1, c1 in p.items():
        for m2, c2 in q.items():
            merged = dict(m1)
            for name, e in m2:
                merged[name] = merged.get(name, 0) + e
            key = tuple(sorted(merged.items()))
            out[key] = out.get(key, 0) + c1 * c2
        if len(out) > limit:
            raise TooLarge
    return {k: v for k, v in out.items() if v}


def polynomial(node, limit=20_000, memo=None):
    """Canonical form: {monomial: coefficient}, a monomial being a sorted tuple of (variable, power)."""
    memo = {} if memo is None else memo
    if id(node) in memo:
        return memo[id(node)]
    kind = node[0]
    if kind == "x":
        out = {((node[1], 1),): Fraction(1)}
    elif kind == "c":
        out = {(): node[1]} if node[1] else {}
    elif kind in "+-":
        out = dict(polynomial(node[1], limit, memo))
        sign = 1 if kind == "+" else -1
        for key, value in polynomial(node[2], limit, memo).items():
            out[key] = out.get(key, 0) + sign * value
        out = {k: v for k, v in out.items() if v}
    elif kind == "*":
        out = _times(polynomial(node[1], limit, memo), polynomial(node[2], limit, memo), limit)
    elif kind == "^":
        out, base = {(): Fraction(1)}, polynomial(node[1], limit, memo)
        for _ in range(node[2]):
            out = _times(out, base, limit)
    else:
        raise ValueError(f"unknown operation: {kind}")
    if len(out) > limit:
        raise TooLarge
    memo[id(node)] = out
    return out


def evaluate(node, point, modulus=None, memo=None):
    memo = {} if memo is None else memo
    if id(node) in memo:
        return memo[id(node)]
    kind = node[0]
    if kind == "x":
        out = point[node[1]]
    elif kind == "c":
        out = node[1] if modulus is None else node[1].numerator * pow(node[1].denominator, -1, modulus)
    else:
        a = evaluate(node[1], point, modulus, memo)
        if kind == "^":
            out = pow(a, node[2], modulus) if modulus else a ** node[2]
        else:
            b = evaluate(node[2], point, modulus, memo)
            out = a + b if kind == "+" else a - b if kind == "-" else a * b
    out = out % modulus if modulus else out
    memo[id(node)] = out
    return out


def names(node, seen=None, out=None):
    seen, out = (set(), set()) if seen is None else (seen, out)
    if id(node) not in seen:
        seen.add(id(node))
        if node[0] == "x":
            out.add(node[1])
        for child in node[1:]:
            if type(child) is tuple and child and child[0] in ("x", "c", "+", "-", "*", "^"):
                names(child, seen, out)
    return out


def degree(node, memo=None):
    """An upper bound on the total degree."""
    memo = {} if memo is None else memo
    if id(node) not in memo:
        kind = node[0]
        memo[id(node)] = (1 if kind == "x" else 0 if kind == "c" else degree(node[1], memo) * node[2] if kind == "^"
                          else degree(node[1], memo) + degree(node[2], memo) if kind == "*"
                          else max(degree(node[1], memo), degree(node[2], memo)))
    return memo[id(node)]


def equivalent(a, b, limit=20_000, trials=8, seed=0) -> Verdict:
    """Exact when the expansions are small enough, otherwise randomized with a stated error bound."""
    rng = random.Random(seed)
    variables = sorted(names(a) | names(b))
    try:
        if polynomial(a, limit) == polynomial(b, limit):
            return Verdict("proved", "identical canonical polynomials over the rationals")
        for _ in range(200):
            point = {v: Fraction(rng.randint(-5, 5)) for v in variables}
            if evaluate(a, point) != evaluate(b, point):
                return Verdict("refuted", "the two graphs differ at a rational point", witness=point)
        return Verdict("refuted", "the canonical polynomials differ")
    except TooLarge:
        pass
    bound, top = 1.0, max(degree(a), degree(b))
    for trial in range(trials):
        prime = PRIMES[trial % len(PRIMES)]
        point = {v: rng.randrange(prime) for v in variables}
        if evaluate(a, point, prime) != evaluate(b, point, prime):
            return Verdict("refuted", "the two graphs differ at a point modulo a prime",
                           witness=dict(point=point, prime=prime))
        bound *= min(1.0, top / prime)
    return Verdict("bounded", f"equal at {trials} random points modulo Mersenne primes from 2^61 - 1 to 2^127 - 1; "
                              "the error bounds the chance of that for two polynomials that differ modulo those "
                              "primes", float(bound))


def multiplications(node, seen=None):
    """Multiplications one evaluation of the graph needs. A shared node counts once, a power k
    costs what repeated squaring costs, and multiplying by 1, -1 or 0 is free."""
    seen = set() if seen is None else seen
    if id(node) in seen or node[0] in "xc":
        return 0
    seen.add(id(node))
    if node[0] == "^":
        k = node[2]
        own = k.bit_length() + bin(k).count("1") - 2 if k > 1 else 0
        return own + multiplications(node[1], seen)
    trivial = any(side[0] == "c" and side[1] in (0, 1, -1) for side in node[1:])
    return (node[0] == "*" and not trivial) + multiplications(node[1], seen) + multiplications(node[2], seen)


def to_sympy(node):
    """The canonical polynomial of a graph as a sympy expression."""
    return sp.Add(*[sp.Rational(value.numerator, value.denominator) * sp.Mul(*[sp.Symbol(name) ** e for name, e in key])
                    for key, value in polynomial(node).items()])


def from_sympy(expr):
    """An arithmetic graph for a polynomial expression, keeping the way the expression is written."""
    if expr.is_Symbol:
        return var(expr.name)
    if expr.is_Rational:
        return const(Fraction(int(expr.p), int(expr.q)))
    if expr.is_Pow and expr.exp.is_Integer and expr.exp >= 0:
        return power(from_sympy(expr.base), int(expr.exp))
    if expr.is_Add or expr.is_Mul:
        parts = [from_sympy(arg) for arg in expr.args]
        out = parts[0]
        for part in parts[1:]:
            out = add(out, part) if expr.is_Add else mul(out, part)
        return out
    raise ValueError(f"not a polynomial expression: {expr}")


def reduce_arithmetic(node):
    """The same polynomial written with fewer multiplications, if factoring or nesting finds such a form.

    Returns (graph, multiplications before, multiplications after, Verdict). A candidate is kept
    only if it expands to the same canonical polynomial, so the verdict is always exact."""
    before = multiplications(node)
    expanded = to_sympy(node)
    symbols = sorted(expanded.free_symbols, key=lambda v: v.name)
    proposals = [sp.factor(expanded)] + [sp.horner(expanded, *symbols[i:], *symbols[:i]) for i in range(len(symbols))]
    best, least = node, before
    for proposal in proposals:
        try:
            candidate = from_sympy(proposal)
        except ValueError:
            continue
        if multiplications(candidate) < least and equivalent(node, candidate).status == "proved":
            best, least = candidate, multiplications(candidate)
    scope = ("identical canonical polynomials over the rationals" if best is not node
             else "unchanged: factoring and nesting found no cheaper form")
    return best, before, least, Verdict("proved", scope)


def conditions(expr):
    """What must be nonzero for a rational expression to be defined: the base of every negative power."""
    return sorted({sp.factor(part.base) for part in sp.preorder_traversal(expr)
                   if part.is_Pow and part.exp.is_number and part.exp.is_negative}, key=str)


def rational_identity(a, b):
    """Are two rational expressions the same function, and where is each one defined?

    Returns (Verdict, what a needs to be nonzero, what b needs to be nonzero). Two expressions
    can be equal as rational functions and still differ as programs at a point where only one
    of them is defined, so the conditions are part of the answer."""
    if isinstance(a, str) or isinstance(b, str):
        raise TypeError("pass sympy expressions: text is not evaluated here")
    a, b = sp.sympify(a), sp.sympify(b)
    needs_a, needs_b = conditions(a), conditions(b)
    difference = sp.cancel(sp.together(a - b))
    if difference == 0:
        scope = "equal as rational functions, wherever both are defined"
        if set(needs_a) != set(needs_b):
            scope += "; they are not defined at the same points"
        return Verdict("proved", scope), needs_a, needs_b
    symbols = sorted(difference.free_symbols, key=lambda v: v.name)
    rng = random.Random(0)
    for _ in range(200):
        point = {v: sp.Rational(rng.randint(-9, 9), rng.randint(1, 5)) for v in symbols}
        try:
            value = difference.subs(point)
        except ZeroDivisionError:
            continue
        if value.is_finite and value != 0:
            return Verdict("refuted", "the two expressions differ at a rational point", witness=point), needs_a, needs_b
    return Verdict("refuted", "the difference does not cancel to zero"), needs_a, needs_b


def chain_cost(dims, order):
    """Scalar multiplications to evaluate a product of matrices of shapes dims[i] x dims[i+1] in this order."""
    if type(order) is int:
        return 0, order, order
    cost_a, left, mid = chain_cost(dims, order[0])
    cost_b, _, right = chain_cost(dims, order[1])
    return cost_a + cost_b + dims[left] * dims[mid + 1] * dims[right + 1], left, right


def best_chain(dims):
    """Cheapest parenthesization, by the classic dynamic program. Returns (multiplications, order)."""
    n = len(dims) - 1
    best = {(i, i): (0, i) for i in range(n)}
    for span in range(1, n):
        for i in range(n - span):
            j = i + span
            best[i, j] = min(((best[i, k][0] + best[k + 1, j][0] + dims[i] * dims[k + 1] * dims[j + 1],
                               (best[i, k][1], best[k + 1, j][1])) for k in range(i, j)), key=lambda c: c[0])
    return best[0, n - 1]


def multiply(matrices, order):
    if type(order) is int:
        return matrices[order]
    return multiply(matrices, order[0]) @ multiply(matrices, order[1])


def same_product(matrices, order_a, order_b) -> Verdict:
    """Two evaluation orders of one chain agree. Exact for integer matrices."""
    a, b = multiply(matrices, order_a), multiply(matrices, order_b)
    if all(np.issubdtype(m.dtype, np.integer) or m.dtype == object for m in matrices):
        return Verdict("proved" if np.array_equal(a, b) else "refuted", "exact integer arithmetic")
    error = float(np.linalg.norm(a - b) / max(np.linalg.norm(a), 1e-300))
    return Verdict("measured" if error < 1e-9 else "refuted", "relative difference in floating point", error)
