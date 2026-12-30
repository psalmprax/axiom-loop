"""Exact bounded algebraic primitives, without general correspondence claims."""
from itertools import permutations, product
from finite_hecke_general import prime


class Field:
    def __init__(self, p, modulus):
        self.p = p
        self.f = tuple(modulus)
        self.n = len(self.f)-1
        if not prime(p) or self.n < 1 or self.f[-1] != 1 or any(not 0 <= x < p for x in self.f):
            raise ValueError("invalid monic modulus")
        # A reducible polynomial has a monic factor of degree <= n/2.
        for d in range(1, self.n//2+1):
            for coeff in product(range(p), repeat=d):
                if not any(self.rem(self.f, coeff+(1,))):
                    raise ValueError("reducible modulus")
        self.q = p**self.n
        self.zero = (0,)*self.n
        self.one = (1,)+(0,)*(self.n-1)

    def rem(self, a, f):
        a = list(a)
        d = len(f)-1
        for i in range(len(a)-1,d-1,-1):
            c = a[i] % self.p
            for j in range(d+1):
                a[i-d+j] = (a[i-d+j]-c*f[j]) % self.p
        return tuple(a[:d])

    def add(self,a,b):
        return tuple((x+y)%self.p for x,y in zip(a,b))

    def mul(self,a,b):
        c = [0]*(2*self.n-1)
        for i,x in enumerate(a):
            for j,y in enumerate(b):
                c[i+j] += x*y
        return tuple(x%self.p for x in self.rem(c,self.f))

    def power(self,a,k):
        if k < 0:
            raise ValueError("nonnegative exponent required")
        b = self.one
        while k:
            if k&1:
                b = self.mul(a,b)
            a = self.mul(a,a)
            k >>= 1
        return b

    def inverse(self,a):
        if a == self.zero:
            raise ZeroDivisionError
        return self.power(a,self.q-2)


def hecke_generator(v,i,q):
    """Right multiplication by a simple reflection in the type A basis."""
    out = {}
    for w,c in v.items():
        s = list(w)
        s[i],s[i+1] = s[i+1],s[i]
        s = tuple(s)
        descending = w[i]>w[i+1]
        out[s] = out.get(s,0)+c*(q if descending else 1)
        if descending:
            out[w] = out.get(w,0)+c*(q-1)
    return {w:c for w,c in out.items() if c}


def type_a_roots(n):
    return tuple(tuple(int(k==i)-int(k==j) for k in range(n))
                 for i in range(n) for j in range(n) if i!=j)


def gl_order(n,q):
    return __import__("math").prod(q**n-q**i for i in range(n))


def verify_hecke(n,q):
    for w in permutations(range(n)):
        v = {w:1}
        def apply(word):
            a = v
            for i in word:
                a = hecke_generator(a,i,q)
            return a
        for i in range(n-1):
            rhs = {w:q}
            for u,c in apply([i]).items():
                rhs[u] = rhs.get(u,0)+(q-1)*c
            assert apply([i,i]) == {u:c for u,c in rhs.items() if c}
            for j in range(i+1,n-1):
                if j==i+1:
                    assert apply([i,j,i]) == apply([j,i,j])
                else:
                    assert apply([i,j]) == apply([j,i])
