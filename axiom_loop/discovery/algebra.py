"""Small, exact proof kernel for positive rational functions of r and s."""
from collections import Counter
from functools import lru_cache


def multiply(x, y):
    out = Counter()
    for (i, j), a in x.items():
        for (u, v), b in y.items():
            out[i+u, j+v] += a*b
    return out


@lru_cache(maxsize=131072)
def fraction(tree):
    one = Counter({(0, 0): 1})
    if isinstance(tree, str):
        return Counter({{"1": (0, 0), "r": (1, 0), "s": (0, 1)}[tree]: 1}), one
    op, x, y = tree
    a, b = fraction(x)
    c, d = fraction(y)
    if op == "+":
        return multiply(a, d) + multiply(b, c), multiply(b, d)
    if op == "*":
        return multiply(a, c), multiply(b, d)
    if op == "/":
        return multiply(a, d), multiply(b, c)
    raise ValueError("invalid operation")


def proportional(lhs, rhs):
    a, b = fraction(lhs)
    c, d = fraction(rhs)
    x, y = multiply(a, d), multiply(b, c)
    if x.keys() != y.keys():
        return False
    first = next(iter(x))
    return all(x[k]*y[first] == y[k]*x[first] for k in x)
