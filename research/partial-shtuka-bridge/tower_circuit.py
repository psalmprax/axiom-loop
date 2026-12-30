"""Exact tower interpolation and reversible binary-field inversion.

Registers are little endian. Gates are CX(control, target) or CCX(a, b, target).
Only the input and XOR target may start dirty. All scratch must finish clean.
"""
from functools import reduce, lru_cache
from operator import xor
from random import Random

from reversible_field import reference
from semilinear_equations import mul, power

# width -> modulus, subfield width, subfield modulus, chain of (i, j) -> i+j
CONFIG = {
    12: (0x1053, 3, 11, [(1, 1), (2, 1), (3, 2), (5, 5), (10, 1)]),
    24: (0x100001b, 4, 19, [(1, 1), (2, 1), (3, 2), (5, 5), (10, 10), (20, 3)]),
}


def bits(a):
    while a:
        low = a & -a
        yield low.bit_length() - 1
        a ^= low


def coordinates(cols, n):
    pivots = {}
    for j, v in enumerate(cols):
        label = 1 << j
        while v:
            i = v.bit_length() - 1
            if i not in pivots:
                pivots[i] = v, label
                break
            v ^= pivots[i][0]
            label ^= pivots[i][1]
    if len(pivots) != n:
        raise ValueError("singular tower")
    for j in range(n):
        v, label = 1 << j, 0
        while v:
            c, mask = pivots[v.bit_length()-1]
            v ^= c
            label ^= mask
        yield label


def small_products(d, p):
    # Diagonal plus symmetric cross terms for degree three. Two levels
    # of carryless Karatsuba for degree four.
    if d == 3:
        for i in range(d):
            out = 0
            for j in range(d):
                out ^= reference(1 << i, 1 << j, d, p)
            yield 1 << i, out
        for i in range(d):
            for j in range(i):
                yield (1 << i) | (1 << j), reference(1 << i, 1 << j, d, p)
    else:
        def rec(width):
            if width == 1:
                yield 1, 1
                return
            h = width // 2
            for a, b in rec(h):
                yield a, b ^ (b << h)
                yield a << h, (b << h) ^ (b << (2*h))
                yield a ^ (a << h), b << h
        for a, b in rec(d):
            yield a, reference(b, 1, d, p)


@lru_cache(None)
def tensor(n):
    p, d, small, _ = CONFIG[n]
    times = lambda a, b: mul(a, b, n, p)
    exp = lambda a, k: power(a, k, n, p)
    # Construct an explicit embedding, checking the subfield polynomial.
    step = ((1 << n)-1) // ((1 << d)-1)
    for base in range(2, 1 << n):
        generator = exp(base, step)
        roots = {exp(generator, i) for i in range((1 << d)-1)}
        if len(roots) == (1 << d)-1:
            break
    root = next(r for r in sorted(roots)
                if reduce(xor, (exp(r, i) for i in bits(small))) == 0)
    embed = [reduce(xor, (exp(root, i) for i in bits(v)), 0) for v in range(1 << d)]
    length = n // d
    cols = [times(1 << i, embed[1 << j]) for i in range(length) for j in range(d)]
    inv = list(coordinates(cols, n))
    points = list(range(2*length-1))
    result = []
    for z in points:
        weight = 1
        for w in points:
            if w != z:
                weight = times(weight, times(2 ^ embed[w], exp(embed[z ^ w], (1 << n)-2)))
        def evaluate(v, z=z):
            acc = 0
            for i in reversed(range(length)):
                acc = mul(acc, z, d, small) ^ ((v >> (d*i)) & ((1 << d)-1))
            return acc
        values = [evaluate(v) for v in inv]
        for form, out in small_products(d, small):
            mask = sum(((v & form).bit_count() & 1) << j for j, v in enumerate(values))
            result.append((mask, times(weight, embed[out])))
    # Bilinearity extends these checks to all pairs of field elements.
    for i in range(n):
        for j in range(n):
            got = reduce(xor, (v for m, v in result if m >> i & m >> j & 1), 0)
            if got != reference(1 << i, 1 << j, n, p):
                raise ValueError("incorrect tensor")
    return tuple(result)


def multiply(n, a, b, out):
    if len({a, b, out}) != 3:
        raise ValueError("operand registers must be disjoint")
    for mask, value in tensor(n):
        i, *rest = bits(mask)
        k, *others = bits(value)
        pre = [(r+j, r+i) for r in (a, b) for j in rest]
        pre += [(out+k, out+j) for j in others]
        yield from pre
        yield a+i, b+i, out+k
        yield from reversed(pre)


def frobenius(n, src, dst, count):
    for i in range(n):
        v = power(1 << i, 1 << count, n, CONFIG[n][0])
        for j in bits(v):
            yield src+i, dst+j


def inverse(n, product_gates=None):
    # A_i = x^(2^i - 1), A_(i+j) = F^j(A_i) A_j.
    # The reusable temporary holds F^j(A_i), including when i == j.
    chain = CONFIG[n][3]
    registers = {1: 0}
    temp = 2*n
    gates = []
    for index, (i, j) in enumerate(chain):
        registers[i+j] = dest = (3+index)*n
        compute = list(frobenius(n, registers[i], temp, j))
        gates.extend(compute)
        if product_gates is None:
            gates.extend(multiply(n, temp, registers[j], dest))
        else:
            offsets = (temp, registers[j], dest)
            gates.extend(tuple(offsets[w//n]+w%n for w in gate) for gate in product_gates)
        gates.extend(reversed(compute))
    return gates + list(frobenius(n, registers[n-1], n, 1)) + gates[::-1]


def execute(gates, state):
    for gate in gates:
        if state >> gate[0] & 1 and (len(gate) == 2 or state >> gate[1] & 1):
            state ^= 1 << gate[-1]
    return state


def benchmark():
    results = {}
    rng = Random(301230)
    for n, (p, _, _, chain) in CONFIG.items():
        gates = inverse(n)
        ccx = sum(len(g) == 3 for g in gates)
        assert len(tensor(n)) == {12: 42, 24: 99}[n]
        assert ccx == 2*len(chain)*len(tensor(n))
        cases = [0, 1, (1 << n)-1] + [rng.getrandbits(n) for _ in range(64)]
        for x in cases:
            target = rng.getrandbits(n)
            output = execute(gates, x | (target << n))
            y = (output >> n) ^ target
            assert output & ((1 << n)-1) == x and output >> (2*n) == 0
            assert (reference(x, y, n, p) == 1 if x else y == 0)
        results[n] = dict(products=len(tensor(n)), basis_pairs=n*n, inverse_cases=len(cases),
                          ccx=ccx, cx=len(gates)-ccx, width=1+max(max(g) for g in gates),
                          schoolbook_ccx_same_chain=2*len(chain)*n*n)
    return results
