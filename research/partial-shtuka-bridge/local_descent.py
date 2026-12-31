"""Finite jets of rank-one Frobenius data over a finite residue field.

Keep the valuation of the modification separate. Never invert the uniformizer
in a truncated ring. For mixed characteristic use standard Witt coordinates.
"""

from dataclasses import dataclass
from itertools import product

from arithmetic_models import total


class Jets:
    def __init__(self, F, length, mixed=True):
        if type(length) is not int or length < 1:
            raise ValueError("positive precision required")
        self.F, self.k, self.mixed = F, length, mixed
        self.mod = F.p**length
        self.zero = (F.zero,) * length
        self.one = (F.one,) + self.zero[1:]

    def _check(self, x):
        if len(x) != self.k or any(
            len(a) != self.F.n
            or any(type(c) is not int or not 0 <= c < self.F.p for c in a)
            for a in x
        ):
            raise ValueError("invalid coordinates")

    def _mul(self, a, b):
        # Polynomial quotient by an integral monic lift of the residue modulus.
        n = self.F.n
        c = [0] * (2 * n - 1)
        for i, x in enumerate(a):
            for j, y in enumerate(b):
                c[i + j] += x * y
        for i in range(len(c) - 1, n - 1, -1):
            for j in range(n):
                c[i - n + j] -= c[i] * self.F.f[j]
        return tuple(x % self.mod for x in c[:n])

    def _lift(self, a):
        # q-th powering contracts differences divisible by p by at least one digit.
        b = self.F.one
        exponent = self.F.q ** (self.k - 1)
        while exponent:
            if exponent & 1:
                b = self._mul(b, a)
            a = self._mul(a, a)
            exponent >>= 1
        return b

    def _encode(self, x):
        F = self.F
        v = F.zero
        for i, a in enumerate(x):
            digit = self._lift(F.power(a, F.p ** (-i % F.n)))
            v = tuple((u + F.p**i * w) % self.mod for u, w in zip(v, digit))
        return v

    def _decode(self, v):
        F = self.F
        x = []
        for i in range(self.k):
            a = tuple(u % F.p for u in v)
            x.append(F.power(a, F.p ** (i % F.n)))
            v = tuple((u - w) // F.p for u, w in zip(v, self._lift(a)))
        return tuple(x)

    def add(self, x, y):
        self._check(x)
        self._check(y)
        if not self.mixed:
            return tuple(self.F.add(a, b) for a, b in zip(x, y))
        return self._decode(
            tuple(a + b for a, b in zip(self._encode(x), self._encode(y)))
        )

    def mul(self, x, y):
        self._check(x)
        self._check(y)
        if not self.mixed:
            return tuple(
                total(self.F, (self.F.mul(x[j], y[i - j]) for j in range(i + 1)))
                for i in range(self.k)
            )
        return self._decode(self._mul(self._encode(x), self._encode(y)))

    def sigma(self, x):
        self._check(x)
        return tuple(self.F.power(a, self.F.p) for a in x)

    def norm(self, x):
        value = self.one
        for _ in range(self.F.n):
            value = self.mul(value, x)
            x = self.sigma(x)
        return value

    def units(self, budget):
        F = self.F
        if (F.q - 1) * F.q ** (self.k - 1) > budget:
            raise ValueError("unit enumeration budget")
        elements = tuple(product(range(F.p), repeat=F.n))
        for x in product(elements, repeat=self.k):
            if x[0] != F.zero:
                yield x

    def inverse(self, x):
        self._check(x)
        if x[0] == self.F.zero:
            raise ValueError("unit required")
        power = (self.F.q - 1) * self.F.q ** (self.k - 1) - 1
        y = self.one
        while power:
            if power & 1:
                y = self.mul(y, x)
            x = self.mul(x, x)
            power >>= 1
        return y


@dataclass(frozen=True)
class Orbit:
    representative: tuple
    norm: tuple
    stabilizer: int
    gauges: dict  # each member u -> b with u b = representative sigma(b)


def unit_orbits(ring, budget=4096):
    """Classify unit parts at any fixed valuation, with explicit gauge witnesses."""
    units = set(ring.units(budget))
    gauges = {}
    stabilizer = 0
    for b in sorted(units):
        ratio = ring.mul(ring.inverse(b), ring.sigma(b))
        gauges.setdefault(ratio, b)
        stabilizer += int(ratio == ring.one)
    if len(gauges) * stabilizer != len(units):
        raise ArithmeticError("orbit-stabilizer mismatch")
    result = []
    remaining = set(units)
    for rep in sorted(units):
        if rep not in remaining:
            continue
        members = {ring.mul(rep, a): b for a, b in gauges.items()}
        norm = ring.norm(rep)
        if not remaining.issuperset(members) or any(
            ring.mul(u, b) != ring.mul(rep, ring.sigma(b)) or ring.norm(u) != norm
            for u, b in members.items()
        ):
            raise ArithmeticError("invalid descent certificate")
        result.append(Orbit(rep, norm, stabilizer, members))
        remaining.difference_update(members)
    return tuple(result)


def check_tower(F, levels, mixed=True):
    """Check compatible (height, unit, gauge) jets starting at precision one.

    Return the compatible transformed units and norms. A norm-one unit has
    trivial descent class when its orbit also contains the identity.
    """
    if not levels:
        raise ValueError("empty tower")
    result = []
    previous = None
    for k, (h, u, b) in enumerate(levels, 1):
        R = Jets(F, k, mixed)
        if type(h) is not int or (previous and previous != (h, u[:-1], b[:-1])):
            raise ValueError("incompatible levels")
        R.inverse(u)
        transformed = R.mul(R.mul(u, R.sigma(b)), R.inverse(b))
        norm = R.norm(u)
        if (
            R.norm(transformed) != norm
            or R.sigma(norm) != norm
            or (result and result[-1] != (h, transformed[:-1], norm[:-1]))
        ):
            raise ArithmeticError("inconsistent Frobenius data")
        result.append((h, transformed, norm))
        previous = h, u, b
    return tuple(result)
