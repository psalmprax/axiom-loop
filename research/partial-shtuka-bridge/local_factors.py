"""Exact finite tests for an elementary abelian Artin family and split tori.

Specializes Rep.eulerFactor and the unramified localPolynomial condition in
constantterm/gln, Challenge.lean (commit 2e2c0bfdd88e). Inputs are unramified
Frobenius classes supplied by the caller. No global existence is inferred.
"""
from collections import Counter
from fractions import Fraction
from itertools import product
from math import gcd, prod, isqrt


def sign(a, x):
    return (-1) ** ((a & x).bit_count() & 1)


def walsh(values):
    """Simultaneous eigenvalues for convolution on (Z/2)^r."""
    out = list(values)
    size = len(out)
    if not size or size & (size-1):
        raise ValueError("not a binary group")
    width = 1
    while width < size:
        for i in range(0, size, width*2):
            for j in range(i, i+width):
                a, b = out[j], out[j+width]
                out[j], out[j+width] = a+b, a-b
        width *= 2
    return tuple(out)


def convolve(f, g):
    if len(f) != len(g) or not f or len(f) & (len(f)-1):
        raise ValueError("incompatible group algebra")
    return tuple(sum(a*g[i ^ j] for j, a in enumerate(f)) for i in range(len(f)))


def recover_character(traces):
    """Recover multiplicities from the full trace table, rejecting virtual negatives."""
    sums = walsh(traces)
    if any(s < 0 or s % len(sums) for s in sums):
        raise ValueError("not a representation character")
    return Counter({j: s//len(sums) for j, s in enumerate(sums) if s})


def tensor(a, b, combine):
    result = Counter()
    for x, u in a.items():
        for y, v in b.items():
            result[combine(x, y)] += u*v
    return result


def torus_convolution(a, b):
    """Split torus Satake on point-supported objects with multiplicities."""
    ranks = {len(x) for x in (*a, *b)}
    if len(ranks) > 1:
        raise ValueError("different tori")
    return tensor(a, b, lambda x, y: tuple(i+j for i, j in zip(x, y, strict=True)))


def reconstruct_signs(rank):
    """Tensor-compatible automorphisms of the fiber functor on simple sign objects."""
    n = 1 << rank
    for basis in product((1, -1), repeat=rank):
        table = tuple(prod(b for i, b in enumerate(basis) if a >> i & 1) for a in range(n))
        if not all(table[a ^ b] == table[a]*table[b] for a in range(n) for b in range(n)):
            raise ValueError("incompatible tensor product")
        yield table


def euler_denominator(roots):
    coeff = [1]
    for root in roots:
        coeff.append(0)
        for i in reversed(range(1, len(coeff))):
            coeff[i] -= root*coeff[i-1]
    return tuple(coeff)


def euler_factor(roots, norm, s):
    if not isinstance(s, int) or norm < 2:
        raise ValueError("requires an integral exponent and norm >= 2")
    t = Fraction(1, norm)**s
    return 1 / prod((1-z*t for z in roots), start=Fraction(1))


def gaussian_artin(p):
    """Permutation realization on the two embeddings of Q(i), odd prime p."""
    if p < 3 or p % 2 == 0 or any(p % i == 0 for i in range(3, 1+isqrt(p), 2)):
        raise ValueError("requires odd prime")
    # Frobenius sends i to i^p. Independently test splitting of X^2+1.
    roots = (1, 1 if p % 4 == 1 else -1)
    split = any((x*x+1) % p == 0 for x in range(p))
    if euler_denominator(roots) != ((1,-2,1) if split else (1,0,-1)):
        raise ValueError("incompatible local data")
    return roots


def ghost(x, p):
    return tuple(sum(p**i * a**(p**(j-i)) for i, a in enumerate(x[:j+1]))
                 for j in range(len(x)))


def witt(a, b, p, op):
    """Truncated p-typical Witt arithmetic over the integers via exact ghost inversion."""
    if p < 2 or any(p % i == 0 for i in range(2, 1+isqrt(p))):
        raise ValueError("prime required")
    if len(a) != len(b) or op not in ("+", "-", "*") or not all(type(x) is int for x in (*a, *b)):
        raise ValueError("incompatible coordinates")
    out = []
    for j, (u, v) in enumerate(zip(ghost(a, p), ghost(b, p), strict=True)):
        target = u+v if op == "+" else u-v if op == "-" else u*v
        val, rem = divmod(target-ghost(out+[0], p)[-1], p**j)
        if rem:
            raise ArithmeticError("nonintegral coordinate")
        out.append(val)
    return tuple(out)


def glue(observations, bound):
    """Unique integer of absolute value <= bound from compatible finite residues."""
    if bound < 0:
        raise ValueError("negative bound")
    x, period = 0, 1
    for residue, modulus in observations:
        if modulus < 2:
            raise ValueError("bad modulus")
        g = gcd(period, modulus)
        diff, rem = divmod(residue-x, g)
        if rem:
            raise ValueError("inconsistent residues")
        m = modulus//g
        x += period*((diff*pow(period//g, -1, m)) % m)
        period *= m
    low, high = -((bound+x)//period), (bound-x)//period
    if low != high:
        raise ValueError("no unique bounded lift")
    return x + low*period


def benchmark():
    checks = 0
    for r in range(1, 7):
        n = 1 << r
        a, b = tuple(i%3 for i in range(n)), tuple(i%5 for i in range(n))
        A, B = walsh(a), walsh(b)
        assert convolve(a, b) == convolve(b, a)
        assert walsh(convolve(a, b)) == tuple(u*v for u,v in zip(A,B))
        assert set(reconstruct_signs(r)) == {tuple(sign(x, y) for y in range(n)) for x in range(n)}
        assert recover_character(tuple(u*v for u,v in zip(A,B))) == tensor(
            recover_character(A), recover_character(B), int.__xor__)
        checks += n
    assert torus_convolution(Counter({(1,2): 2}), Counter({(-1,3): 3})) == {(0,5): 6}
    primes = (3, 5, 7, 11, 13, 17, 19, 23, 29, 31)
    for p in primes:
        roots = gaussian_artin(p)
        value = euler_factor(roots, p, 2)
        assert value == (Fraction(p*p, p*p-1)**2 if p % 4 == 1 else Fraction(p**4, p**4-1))
        assert euler_factor([x*y for x in roots for y in roots], p, 2) == value**2
    for p in (2, 3, 5, 7):
        x, y = (2, -1, 0, 1, 2), (-1, 2, 3, 0, 1)
        assert witt(witt(x, y, p, "+"), y, p, "-") == x
        assert ghost(witt(x, y, p, "*"), p) == tuple(u*v for u,v in zip(ghost(x,p), ghost(y,p)))
    for x in range(-100,101):
        assert glue([(x % k, k) for k in (8, 12, 25)], 100) == x
    for fn, args in [(glue, ([(1,4),(2,6)],10)), (glue, ([(0,2)],10)),
                     (recover_character, ((1,0),)), (gaussian_artin,(2,)), (witt,((1,), (2,), 4, "+"))]:
        try:
            fn(*args)
        except ValueError:
            continue
        raise AssertionError("invalid input accepted")
    return dict(sign_objects=checks, good_primes=len(primes), bounded_lifts=201,
                witt_primes=4, negative_controls=5)
