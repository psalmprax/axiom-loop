"""Exact local exterior and symmetric power transfers in characteristic zero."""

from itertools import combinations, combinations_with_replacement
from math import comb

from quadratic_correspondence import Local
from sympy import zeros


def _action(A, labels, exterior, derivative=False):
    """Expand products of basis vectors or use the Leibniz rule on a generator."""
    index = {v: i for i, v in enumerate(labels)}
    out = zeros(len(index))
    if exterior and not derivative:
        # Computing minors directly avoids an exponential intermediate
        # expansion for the top exterior power of a dense matrix.
        for j, columns in enumerate(labels):
            for i, rows in enumerate(labels):
                out[i, j] = A.extract(rows, columns).det()
        return out
    for j, word in enumerate(labels):
        for active in range(len(word)) if derivative else [None]:
            terms = {(): 1}
            for position, k in enumerate(word):
                new = {}
                for prefix, c in terms.items():
                    for i in range(A.rows) if active in (None, position) else (k,):
                        factor = A[i, k] if active in (None, position) else 1
                        if not factor or (exterior and i in prefix):
                            continue
                        if exterior and sum(a > i for a in prefix) % 2:
                            factor = -factor
                        key = tuple(sorted(prefix + (i,)))
                        new[key] = new.get(key, 0) + c * factor
                terms = new
            for key, c in terms.items():
                out[index[key], j] += c
    return out


def transfer(local, degree, kind="symmetric", twist=0, budget=64):
    """Apply Sym^d or wedge^d and an integral determinant twist before invariants."""
    n = local.phi.rows
    if (
        type(degree) is not int
        or degree < 0
        or type(twist) is not int
        or kind not in ("symmetric", "exterior")
        or not n
    ):
        raise ValueError("invalid transfer")
    wedge = kind == "exterior"
    if wedge and degree > n:
        raise ValueError("zero exterior representation")
    size = comb(n, degree) if wedge else comb(n + degree - 1, degree)
    if size > budget or degree > budget:
        raise ValueError("transfer budget")
    local.polynomial()
    basis = tuple(
        (combinations if wedge else combinations_with_replacement)(range(n), degree)
    )

    def action(A):
        return _action(A, basis, wedge) * A.det() ** twist

    # The differential of a determinant twist vanishes on nilpotent N.
    result = Local(
        local.p,
        action(local.phi),
        action(local.inertia),
        _action(local.N, basis, wedge, True),
    )
    result.polynomial()
    return result


def unramified_polynomial(coefficients, degree, kind="symmetric", budget=64):
    """Compute independently from det(1-T F) via power sums and Newton identities.

    No matrix or eigenvectors are used. A truncated ramified Euler polynomial
    alone cannot determine a transfer.
    """
    from fractions import Fraction

    c = tuple(Fraction(x) for x in coefficients)
    n = len(c) - 1
    if n < 1 or c[0] != 1 or not c[-1] or type(degree) is not int or degree < 0:
        raise ValueError("invalid unramified factor or degree")
    if kind not in ("symmetric", "exterior") or (kind == "exterior" and degree > n):
        raise ValueError("invalid power")
    size = comb(n, degree) if kind == "exterior" else comb(n + degree - 1, degree)
    if size > budget or degree > budget:
        raise ValueError("transfer budget")
    traces = [n]
    for k in range(1, size * degree + 1):
        traces.append(
            -(k * c[k] if k <= n else 0)
            - sum(c[i] * traces[k - i] for i in range(1, min(n, k - 1) + 1))
        )
    out = [Fraction(1)]
    powers = [None]
    for k in range(1, size + 1):
        values = [Fraction(1)]
        for j in range(1, degree + 1):
            values.append(
                sum(
                    ((-1) ** (i - 1) if kind == "exterior" else 1)
                    * traces[k * i]
                    * values[j - i]
                    for i in range(1, j + 1)
                )
                / j
            )
        powers.append(values[-1])
        out.append(-sum(out[k - i] * powers[i] for i in range(1, k + 1)) / k)
    return tuple(out)
