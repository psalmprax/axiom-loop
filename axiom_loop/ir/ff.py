"""Exact characteristic-two polynomial-basis FF dialect and certified term tensors."""
from dataclasses import dataclass


def _rem(a, p):
    while a and a.bit_length() >= p.bit_length():
        a ^= p << (a.bit_length() - p.bit_length())
    return a


def _gcd(a, b):
    while b:
        a, b = b, _rem(a, b)
    return a


@dataclass(frozen=True)
class Field:
    degree: int
    modulus: int

    def __post_init__(self):
        if type(self.degree) is not int or not 1 <= self.degree <= 24:
            raise ValueError('degree outside FF dialect')
        if type(self.modulus) is not int or self.modulus.bit_length() != self.degree + 1 or not self.modulus & 1:
            raise ValueError('invalid polynomial')
        x = _rem(2, self.modulus)
        q = x
        for i in range(1, self.degree + 1):
            q = self.mul(q, q)
            if i <= self.degree // 2 and _gcd(q ^ x, self.modulus) != 1:
                raise ValueError('reducible modulus')
        if q != x:
            raise ValueError('reducible modulus')

    def check(self, x):
        if type(x) is not int or not 0 <= x < (1 << self.degree):
            raise ValueError('value outside field')
        return x

    def mul(self, a, b):
        self.check(a); self.check(b)
        c = 0
        while b:
            if b & 1:
                c ^= a
            b >>= 1
            a <<= 1
            if a >> self.degree:
                a ^= self.modulus
        return c


@dataclass(frozen=True)
class Bilinear:
    """x,y : F; z : F; operation z ^= x*y, arbitrary initial z."""
    field: Field
    terms: tuple[tuple[int, int, int], ...]

    def __post_init__(self):
        if type(self.terms) is not tuple or not self.terms:
            raise ValueError('immutable nonempty tensor required')
        for term in self.terms:
            if type(term) is not tuple or len(term) != 3 or any(not self.field.check(m) for m in term):
                raise ValueError('invalid term')
        # Degree-two tensor identity on all ordered polynomial basis pairs.
        n = self.field.degree
        for i in range(n):
            for j in range(n):
                if self.eval(1 << i, 1 << j) != self.field.mul(1 << i, 1 << j):
                    raise ValueError(f'not field multiplication at basis pair {i},{j}')

    def eval(self, a, b):
        self.field.check(a); self.field.check(b)
        z = 0
        for x,y,w in self.terms:
            if (a & x).bit_count() & (b & y).bit_count() & 1:
                z ^= w
        return z


@dataclass(frozen=True)
class CoordinateBilinear:
    """Explicit left/right/output coordinate tensor (e.g. actual DQI isotopy).

    This is distinct from a polynomial-basis Field: the caller supplies the
    basis products from a separately declared reference and must bind that
    reference to any external artifact before claiming source equivalence.
    """
    degree: int
    basis_products: tuple[tuple[int,...], ...]
    terms: tuple[tuple[int,int,int], ...]

    def __post_init__(self):
        n=self.degree
        if type(n) is not int or not 1<=n<=24 or type(self.basis_products) is not tuple or len(self.basis_products)!=n:
            raise ValueError('invalid coordinate tensor')
        def value(x): return type(x) is int and 0<=x<1<<n
        if any(type(r) is not tuple or len(r)!=n or any(not value(v) for v in r) for r in self.basis_products):
            raise ValueError('invalid coordinate product')
        if type(self.terms) is not tuple or not self.terms or any(type(t) is not tuple or len(t)!=3 or any(not value(v) or not v for v in t) for t in self.terms):
            raise ValueError('invalid coordinate terms')
        for i in range(n):
            for j in range(n):
                got=0
                for a,b,w in self.terms:
                    if (a>>i)&(b>>j)&1: got^=w
                if got!=self.basis_products[i][j]: raise ValueError('coordinate tensor mismatch')

    def basis_product(self,i,j): return self.basis_products[i][j]
