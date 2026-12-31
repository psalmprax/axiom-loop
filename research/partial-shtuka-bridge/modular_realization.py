"""Level-one cusp realizations via two independent finite computations.

The geometric side uses stack-weighted moments over all short Weierstrass
models at small finite fields. The Fourier side uses Delta, E4 and E6.
"""

from collections import Counter
from functools import lru_cache
from itertools import product

from extension_fields import Field
from finite_hecke_general import prime
from sympy import Matrix, diag, eye, simplify, zeros


def dimension(k):
    if type(k) is not int or k % 2 or not 4 <= k <= 72:
        raise ValueError("even weight 4 through 72 required")
    return k // 12 - int(k % 12 == 2)


def _place(p):
    if type(p) is not int or not 5 <= p <= 257 or not prime(p):
        raise ValueError("prime between 5 and 257 required")


@lru_cache(maxsize=32)
def _stack_counts(p, m):
    _place(p)
    if type(m) is not int or not 1 <= m <= 3 or p**m > 257:
        raise ValueError("extension budget exceeded")
    for coeff in product(range(p), repeat=m):
        try:
            F = Field(p, coeff + (1,))
            break
        except ValueError:
            continue
    else:
        raise ArithmeticError("no field presentation")
    values = list(product(range(p), repeat=m))
    squares = Counter(F.mul(a, a) for a in values)
    # chi(x+b) is the number of square roots minus one.
    rows = {x: tuple(squares[F.add(x, b)] - 1 for b in values) for x in values}
    cube = {x: F.power(x, 3) for x in values}

    def scalar(n):
        return (n % p,) + (0,) * (m - 1)

    bterms = [F.mul(scalar(27), F.mul(b, b)) for b in values]
    counts = Counter()
    for a in values:
        cols = [rows[F.add(cube[x], F.mul(a, x))] for x in values]
        aterm = F.mul(scalar(4), cube[a])
        for bterm, values_at_b in zip(bterms, zip(*cols)):
            if F.add(aterm, bterm) != F.zero:
                counts[-sum(values_at_b)] += 1
    if sum(counts.values()) != F.q * (F.q - 1):
        raise ArithmeticError("invalid stack mass")
    return tuple(sorted(counts.items()))


def geometric_trace(k, p, m=1):
    """Trace of Frobenius^m on parabolic cohomology by Eichler–Shimura."""
    dimension(k)
    counts = _stack_counts(p, m)
    q = p**m
    total = 0
    for t, count in counts:
        # Symmetric power trace on the standard two-dimensional local system.
        previous, current = 0, 1
        for _ in range(k - 2):
            previous, current = current, t * current - q * previous
        total += count * current
    trace, rem = divmod(-total, q - 1)
    if rem:
        raise ArithmeticError("nonintegral stack trace")
    return trace - 1  # boundary contribution


def geometric_factor(k, p):
    """Newton identities on the first half, then Poincare duality."""
    n = dimension(k)
    _place(p)
    traces = [0] + [geometric_trace(k, p, m) for m in range(1, n + 1)]
    c = [1]
    for i in range(1, n + 1):
        value, r = divmod(-sum(c[i - j] * traces[j] for j in range(1, i + 1)), i)
        if r:
            raise ArithmeticError("nonintegral coefficient")
        c.append(value)
    return tuple(c + [c[i] * p ** ((k - 1) * (n - i)) for i in reversed(range(n))])


def _cusp_basis(k, N):
    """Triangular q-expansion basis, member j begins in degree j."""

    def mul(a, b):
        return [sum(a[i] * b[j - i] for i in range(j + 1)) for j in range(N + 1)]

    def eisenstein(power, scale):
        coeff = [1] + [0] * N
        for i in range(1, N + 1):
            for j in range(i, N + 1, i):
                coeff[j] += scale * i**power
        return coeff

    e4 = eisenstein(3, 240)
    e6 = eisenstein(5, -504)
    delta = [(x - y) // 1728 for x, y in zip(mul(mul(e4, e4), e4), mul(e6, e6))]
    power = [1] + [0] * N
    basis = []
    for j in range(1, dimension(k) + 1):
        power = mul(power, delta)
        weight = k - 12 * j
        value = power
        if weight % 4:
            value = mul(value, e6)
            weight -= 6
        for _ in range(weight // 4):
            value = mul(value, e4)
        basis.append(value)
    return basis


def hecke_matrix(k, p):
    n = dimension(k)
    _place(p)
    if not n:
        return zeros(0)
    # Solve with n coefficients, check the next two unused coefficients.
    rows = n + 2
    forms = _cusp_basis(k, rows * p)
    B = Matrix(rows, n, lambda i, j: forms[j][i + 1])

    def coefficient(i, j):
        m = int(i) + 1
        f = forms[j]
        return f[p * m] + (p ** (k - 1) * f[m // p] if m % p == 0 else 0)

    T = Matrix(rows, n, coefficient)
    result = B[:n, :].inv() * T[:n, :]
    if B * result != T:
        raise ArithmeticError("Hecke action failed on held-out coefficients")
    return result


def realization(k, p):
    """Companion model with the local characteristic polynomial, up to convention."""
    T = hecke_matrix(k, p)
    n = T.rows
    return T.row_join(-(p ** (k - 1)) * eye(n)).col_join(eye(n).row_join(zeros(n)))


def hecke_projectors(k, p):
    """Algebraic spectral summands in a doubled Hecke realization."""
    T = hecke_matrix(k, p)
    if T.rows > 2 or not T.rows:
        raise ValueError("projector budget: dimensions one or two")
    H = diag(T, T)
    I = eye(H.rows)
    result = {}
    for value in T.eigenvals():
        P = I
        for other in T.eigenvals():
            if value != other:
                P = P * (H - other * I) / (value - other)
        P = P.applyfunc(simplify)
        if (P * P - P).applyfunc(simplify).is_zero_matrix is not True or (
            H * P - value * P
        ).applyfunc(simplify).is_zero_matrix is not True:
            raise ArithmeticError("uncertified Hecke projector")
        result[value] = P
    if (sum(result.values(), zeros(H.rows)) - I).applyfunc(
        simplify
    ).is_zero_matrix is not True:
        raise ArithmeticError("incomplete projector family")
    return result
