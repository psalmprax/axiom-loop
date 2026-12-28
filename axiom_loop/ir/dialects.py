"""Experimental TN, POLY and SYMP subsets for binary bilinear oracles."""

from dataclasses import dataclass

from scientia_x.omega_ir_equalities import saturate

from .joint import extract


@dataclass(frozen=True)
class TensorNetwork:
    """Single contraction of two input vectors and a binary coefficient tensor."""

    dims: tuple
    terms: tuple

    def __post_init__(self):
        if (
            type(self.dims) is not tuple
            or len(self.dims) != 3
            or any(type(n) is not int or not 1 <= n <= 32 for n in self.dims)
            or type(self.terms) is not tuple
            or len(self.terms) > 4096
        ):
            raise ValueError("TN dimensions")
        for t in self.terms:
            if (
                type(t) is not tuple
                or len(t) != 3
                or any(
                    type(x) is not int or not 0 < x < 1 << n
                    for x, n in zip(t, self.dims)
                )
            ):
                raise ValueError("TN term")

    def poly(self):
        a, b, c = self.dims
        out = [set() for _ in range(c)]
        for x, y, z in self.terms:
            for i in bits(x):
                for j in bits(y):
                    for k in bits(z):
                        out[k].symmetric_difference_update([(i, a + j)])
        return Polynomial(a, b, tuple(tuple(sorted(s)) for s in out))


def bits(m):
    return [i for i in range(m.bit_length()) if m >> i & 1]


@dataclass(frozen=True)
class Polynomial:
    """One canonical square-free bilinear polynomial per target bit."""

    left: int
    right: int
    outputs: tuple

    def __post_init__(self):
        if (
            any(type(n) is not int or not 1 <= n <= 32 for n in (self.left, self.right))
            or type(self.outputs) is not tuple
            or not 1 <= len(self.outputs) <= 32
        ):
            raise ValueError("POLY dimensions")
        for row in self.outputs:
            if (
                type(row) is not tuple
                or tuple(sorted(set(row))) != row
                or any(
                    type(i) is not int
                    or type(j) is not int
                    or not 0 <= i < self.left <= j < self.left + self.right
                    for i, j in row
                )
            ):
                raise ValueError("noncanonical bilinear monomial")

    def direct(self):
        return [
            ["CCX", i, j, self.left + self.right + k]
            for k, row in enumerate(self.outputs)
            for i, j in row
        ]


@dataclass(frozen=True)
class Symplectic:
    """CNOT subgroup. Columns give the images of the X and Z generators."""

    x: tuple
    z: tuple

    def __post_init__(self):
        n = len(self.x)
        if (
            type(self.x) is not tuple
            or type(self.z) is not tuple
            or not 1 <= n <= 128
            or len(self.z) != n
            or any(type(x) is not int or not 0 < x < 1 << n for x in self.x + self.z)
        ):
            raise ValueError("SYMP matrix")
        if any(
            ((a & b).bit_count() & 1) != (i == j)
            for i, a in enumerate(self.x)
            for j, b in enumerate(self.z)
        ):
            raise ValueError("non-symplectic action")

    @classmethod
    def from_cx(cls, n, gates):
        if type(n) is not int or not 1 <= n <= 128:
            raise ValueError("SYMP width")
        x = z = tuple(1 << i for i in range(n))
        for op, a, b in gates:
            if (
                op != "CX"
                or a == b
                or any(type(q) is not int or not 0 <= q < n for q in (a, b))
            ):
                raise ValueError("only CNOT supported")
            x = tuple(m ^ (((m >> a) & 1) << b) for m in x)
            z = tuple(m ^ (((m >> b) & 1) << a) for m in z)
        return cls(x, z)


def lower(tn):
    a, b, c = tn.dims
    gates = []
    for left, right, out in tn.terms:
        x, *xs = bits(left)
        y, *ys = [a + i for i in bits(right)]
        z, *zs = [a + b + i for i in bits(out)]
        changes = (
            [["CX", i, x] for i in xs]
            + [["CX", i, y] for i in ys]
            + [["CX", z, i] for i in zs]
        )
        Symplectic.from_cx(a + b + c, changes)
        gates.extend(changes)
        gates.append(["CCX", x, y, z])
        gates.extend(reversed(changes))
    return gates


def check_path(tn, result):
    state = list(tn.terms)
    for edge in result["proof"]:
        old, new = [
            TensorNetwork(tn.dims, tuple(map(tuple, edge[k])))
            for k in ("remove", "insert")
        ]
        if len(old.terms) != 2 or len(new.terms) > 2 or old.poly() != new.poly():
            raise ValueError("invalid tensor equality")
        for term in old.terms:
            state.remove(term)
        state.extend(new.terms)
    final = TensorNetwork(tn.dims, tuple(sorted(state)))
    if final.terms != tuple(map(tuple, result["terms"])) or final.poly() != tn.poly():
        raise ValueError("bad extraction")
    return final


def compile_network(tn, limit=256):
    result = saturate(tn.terms, limit)
    best = check_path(tn, result)
    ref = tn.poly().direct()
    if not ref:
        raise ValueError("zero oracle outside the job grammar")
    choices = [
        {"gates": g, "scratch": 0, "starts": [0]} for g in (ref, lower(tn), lower(best))
    ]
    width = sum(tn.dims)
    job = {"wires": list(range(width)), "reference": ref, "choices": choices}
    return result, extract([job], width, 0)
