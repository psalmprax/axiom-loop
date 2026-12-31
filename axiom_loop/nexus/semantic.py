"""AXIOM-NEXUS R2: bounded exact semantic canonicalization.

No inference from observations, labels, or holdout scores. Provenance remains in
R1 syntax envelopes; the R2 semantic key omits provenance only so independently
produced representations can share an exact mathematical class.
"""
from __future__ import annotations

import hashlib
import importlib.util
import random
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

from axiom_loop.nexus.contract import (
    ContractError, canonical_bytes, content_id, finite_field, make_problem,
    rational, validate_problem,
)

SEMANTIC_SCHEMA = "axiom-nexus/semantic-2"
MAX_VARIABLES = 4
MAX_DEGREE = 12
MAX_TERMS = 512
MAX_POLY_OPS = 50_000
MAX_COEFF_BITS = 4096
MAX_AST_NODES = 1024
MAX_AST_DEPTH = 32
MAX_MATRIX = 8
ZERO_UNIT = (0,) * 7
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]*\Z")


class SemanticError(ValueError):
    """Unsupported, ill-defined or ambiguous semantic representation."""


def _exact_keys(obj: object, keys: set[str], label: str) -> dict[str, Any]:
    if type(obj) is not dict or set(obj) != keys:
        raise SemanticError(f"{label} requires exactly {sorted(keys)}")
    return obj


def _name(obj: object, label: str) -> str:
    if type(obj) is not str or not _NAME.fullmatch(obj):
        raise SemanticError(f"{label} must be an explicit nonempty identifier")
    return obj


def _unit(obj: object) -> tuple[int, ...]:
    if (type(obj) is not list or len(obj) != 7
            or any(type(x) is not int or not -64 <= x <= 64 for x in obj)):
        raise SemanticError("unit must be seven exact bounded SI dimension exponents")
    return tuple(obj)


def _unit_add(a: tuple[int, ...], b: tuple[int, ...], scale: int = 1) -> tuple[int, ...]:
    out = tuple(x + scale * y for x, y in zip(a, b, strict=True))
    if any(not -64 <= v <= 64 for v in out):
        raise SemanticError("dimension exponent growth exceeds bound")
    return out


def _fraction(tag: object) -> Fraction:
    v = _exact_keys(tag, {"type", "numerator", "denominator"}, "rational scalar")
    if v["type"] != "rational" or type(v["numerator"]) is not int or type(v["denominator"]) is not int:
        raise SemanticError("constants require explicit canonical rational tags")
    if v != rational(v["numerator"], v["denominator"]):
        raise SemanticError("noncanonical rational")
    return Fraction(v["numerator"], v["denominator"])


def _context(problem: dict[str, Any], units: dict[str, list[int]]) -> dict[str, Any]:
    # Text assumptions and constraints are exact tokens, not parsed, reordered or
    # inferred equivalent. This intentionally refuses some legitimate merges.
    return {"domain": problem["domain"], "objective": problem["objective"],
            "assumptions": problem["assumptions"], "constraints": problem["constraints"],
            "units": units}


Poly = dict[tuple[int, ...], Fraction]


class _Polynomial:
    def __init__(self, names: list[str], roles: list[str], units: dict[str, tuple[int, ...]]):
        self.roles = sorted(roles)
        self.index = {name: self.roles.index(role) for name, role in zip(names, roles, strict=True)}
        self.units = units
        self.zero_monomial = (0,) * len(names)
        self.nodes = 0
        self.operations = 0

    def _check(self, p: Poly) -> Poly:
        clean = {m: q for m, q in p.items() if q}
        if len(clean) > MAX_TERMS:
            raise SemanticError("polynomial term budget exceeded")
        if any(sum(m) > MAX_DEGREE for m in clean):
            raise SemanticError("polynomial degree budget exceeded")
        if any(max(q.numerator.bit_length(), q.denominator.bit_length()) > MAX_COEFF_BITS
               for q in clean.values()):
            raise SemanticError("exact coefficient bit budget exceeded")
        return clean

    @staticmethod
    def _coefficient(q: Fraction) -> Fraction:
        if max(q.numerator.bit_length(), q.denominator.bit_length()) > MAX_COEFF_BITS:
            raise SemanticError("intermediate exact coefficient bit budget exceeded")
        return q

    def _store(self, out: Poly, monomial: tuple[int, ...], coefficient: Fraction) -> None:
        q = self._coefficient(coefficient)
        if q:
            out[monomial] = q
            if len(out) > MAX_TERMS:
                raise SemanticError("intermediate polynomial term budget exceeded")
        else:
            out.pop(monomial, None)

    def _op(self, amount: int) -> None:
        self.operations += amount
        if self.operations > MAX_POLY_OPS:
            raise SemanticError("polynomial arithmetic budget exceeded")

    def add(self, a: Poly, b: Poly, sign: int = 1) -> Poly:
        out = dict(a)
        self._op(len(b))
        for m, q in b.items():
            self._store(out, m, out.get(m, Fraction()) + sign * q)
        return self._check(out)

    def mul(self, a: Poly, b: Poly) -> Poly:
        self._op(len(a) * len(b))
        out: Poly = {}
        for m, q in a.items():
            for n, r in b.items():
                k = tuple(x + y for x, y in zip(m, n, strict=True))
                if sum(k) > MAX_DEGREE:
                    raise SemanticError("intermediate polynomial degree exceeds bound")
                product = self._coefficient(q * r)
                self._store(out, k, out.get(k, Fraction()) + product)
        return self._check(out)

    def scale(self, a: Poly, coefficient: Fraction) -> Poly:
        self._op(len(a))
        return self._check({m: self._coefficient(q * coefficient) for m, q in a.items()})

    def compile(self, node: object, depth: int = 0) -> tuple[Poly, tuple[int, ...]]:
        self.nodes += 1
        if self.nodes > MAX_AST_NODES or depth > MAX_AST_DEPTH:
            raise SemanticError("expression structural budget exceeded")
        if type(node) is not dict:
            raise SemanticError("expression must be a strict AST object")
        op = node.get("op")
        if op == "const":
            v = _exact_keys(node, {"op", "value", "unit"}, "constant")
            q = _fraction(v["value"])
            return self._check({self.zero_monomial: q}), _unit(v["unit"])
        if op == "var":
            v = _exact_keys(node, {"op", "name"}, "variable")
            name = _name(v["name"], "variable")
            if name not in self.index:
                raise SemanticError("undeclared variable")
            exp = [0] * len(self.index); exp[self.index[name]] = 1
            return {tuple(exp): Fraction(1)}, self.units[name]
        if op == "neg":
            v = _exact_keys(node, {"op", "arg"}, "negation")
            p, u = self.compile(v["arg"], depth + 1)
            return self.scale(p, Fraction(-1)), u
        if op == "pow":
            v = _exact_keys(node, {"op", "base", "exponent"}, "power")
            e = v["exponent"]
            if type(e) is not int or not 0 <= e <= MAX_DEGREE:
                raise SemanticError("polynomial power requires bounded nonnegative integer")
            p, u = self.compile(v["base"], depth + 1)
            if not p and e == 0:
                raise SemanticError("zero to zero power is not admitted")
            out = {self.zero_monomial: Fraction(1)}
            for _ in range(e):
                out = self.mul(out, p)
            return out, _unit_add(ZERO_UNIT, u, e)
        if op not in ("add", "sub", "mul", "div"):
            raise SemanticError("unknown or nonpolynomial operator")
        v = _exact_keys(node, {"op", "left", "right"}, "binary operator")
        a, ua = self.compile(v["left"], depth + 1)
        b, ub = self.compile(v["right"], depth + 1)
        if op in ("add", "sub"):
            if ua != ub:
                raise SemanticError("addition/subtraction of unequal dimensions")
            return self.add(a, b, -1 if op == "sub" else 1), ua
        if op == "mul":
            return self.mul(a, b), _unit_add(ua, ub)
        if set(b) != {self.zero_monomial} or not b[self.zero_monomial]:
            raise SemanticError("division requires exact nonzero constant polynomial; poles not assumed away")
        return self.scale(a, 1 / b[self.zero_monomial]), _unit_add(ua, ub, -1)


def _polynomial(problem: dict[str, Any]) -> dict[str, Any]:
    if problem["domain"] not in {"rational", "symbolic"}:
        raise SemanticError("rational polynomial requires rational or symbolic domain")
    data = _exact_keys(problem["inputs"], {"representation", "variables", "expression", "output_unit"},
                       "rational polynomial IR")
    raw_vars = data["variables"]
    if type(raw_vars) is not list or not 1 <= len(raw_vars) <= MAX_VARIABLES:
        raise SemanticError("bounded nonempty variable list required")
    variables = [_exact_keys(v, {"name", "role"}, "variable binding") for v in raw_vars]
    names = [_name(v["name"], "local name") for v in variables]
    roles = [_name(v["role"], "semantic role") for v in variables]
    if len(set(names)) != len(names) or len(set(roles)) != len(roles):
        raise SemanticError("variable role map must be bijective")
    if set(problem["units"]) != set(names):
        raise SemanticError("explicit units required exactly for declared local variables")
    units = {name: _unit(problem["units"][name]) for name in names}
    compiler = _Polynomial(names, roles, units)
    poly, output_unit = compiler.compile(data["expression"])
    if output_unit != _unit(data["output_unit"]):
        raise SemanticError("declared output dimension disagrees with expression")
    role_units = {role: list(units[name]) for name, role in zip(names, roles, strict=True)}
    return {"schema": SEMANTIC_SCHEMA, "representation": "rational_polynomial",
            "context": _context(problem, role_units), "roles": compiler.roles,
            "output_unit": list(output_unit),
            "terms": [{"powers": list(m), "coefficient": rational(q.numerator, q.denominator)}
                      for m, q in sorted(poly.items())]}


class _Field:
    """Independent coefficient-vector arithmetic over explicitly supplied GF(p^d)."""
    def __init__(self, prime: object, modulus: object):
        if type(prime) is not int or type(modulus) is not list or len(modulus) < 2:
            raise SemanticError("invalid explicit finite field")
        if prime > 65521 or len(modulus) - 1 > 8:
            raise SemanticError("semantic finite field resource bound exceeded")
        # R1 exact Rabin irreducibility and canonical field definition.
        finite_field(prime, modulus, [0] * (len(modulus) - 1))
        self.p = prime
        self.modulus = list(modulus)
        self.d = len(modulus) - 1
        self.zero = (0,) * self.d
        self.one = (1,) + (0,) * (self.d - 1)

    def decode(self, value: object) -> tuple[int, ...]:
        v = _exact_keys(value, {"type", "prime", "modulus", "coefficients"}, "field scalar")
        if v["type"] != "finite_field" or v["prime"] != self.p or v["modulus"] != self.modulus:
            raise SemanticError("finite field mismatch; no implicit isomorphism")
        checked = finite_field(v["prime"], v["modulus"], v["coefficients"])
        if checked != v:
            raise SemanticError("noncanonical field scalar")
        return tuple(v["coefficients"])

    def encode(self, value: tuple[int, ...]) -> dict[str, Any]:
        return finite_field(self.p, self.modulus, list(value))

    def add(self, a: tuple[int, ...], b: tuple[int, ...]) -> tuple[int, ...]:
        return tuple((x + y) % self.p for x, y in zip(a, b, strict=True))

    def sub(self, a: tuple[int, ...], b: tuple[int, ...]) -> tuple[int, ...]:
        return tuple((x - y) % self.p for x, y in zip(a, b, strict=True))

    def mul(self, a: tuple[int, ...], b: tuple[int, ...]) -> tuple[int, ...]:
        r = [0] * (2 * self.d - 1)
        for i, x in enumerate(a):
            for j, y in enumerate(b):
                r[i + j] = (r[i + j] + x * y) % self.p
        for k in range(len(r) - 1, self.d - 1, -1):
            c = r[k]
            for j in range(self.d):
                r[k - self.d + j] = (r[k - self.d + j] - c * self.modulus[j]) % self.p
        return tuple(r[:self.d])

    def inv(self, a: tuple[int, ...]) -> tuple[int, ...]:
        if a == self.zero:
            raise SemanticError("inverse of zero")
        result = self.one; exponent = self.p ** self.d - 2
        while exponent:
            if exponent & 1:
                result = self.mul(result, a)
            a = self.mul(a, a); exponent >>= 1
        return result

    def matrix(self, raw: object, rows: int, cols: int) -> list[list[tuple[int, ...]]]:
        if type(raw) is not list or len(raw) != rows:
            raise SemanticError("matrix row dimension mismatch")
        if any(type(r) is not list or len(r) != cols for r in raw):
            raise SemanticError("matrix column dimension mismatch")
        return [[self.decode(x) for x in row] for row in raw]

    def product(self, a: list[list[tuple[int, ...]]], b: list[list[tuple[int, ...]]]) -> list[list[tuple[int, ...]]]:
        if not a or not b or len(a[0]) != len(b):
            raise SemanticError("matrix product dimensions mismatch")
        out = [[self.zero for _ in range(len(b[0]))] for _ in a]
        for i in range(len(a)):
            for j in range(len(b[0])):
                v = self.zero
                for k in range(len(b)):
                    v = self.add(v, self.mul(a[i][k], b[k][j]))
                out[i][j] = v
        return out

    def inverse_matrix(self, a: list[list[tuple[int, ...]]]) -> list[list[tuple[int, ...]]]:
        n = len(a)
        if not n or any(len(row) != n for row in a):
            raise SemanticError("chart must be square")
        r = [row[:] + [self.one if i == j else self.zero for j in range(n)] for i, row in enumerate(a)]
        for j in range(n):
            pivot = next((i for i in range(j, n) if r[i][j] != self.zero), None)
            if pivot is None:
                raise SemanticError("singular coordinate chart")
            r[j], r[pivot] = r[pivot], r[j]
            inv = self.inv(r[j][j]); r[j] = [self.mul(x, inv) for x in r[j]]
            for i in range(n):
                if i != j:
                    q = r[i][j]
                    r[i] = [self.sub(x, self.mul(q, y)) for x, y in zip(r[i], r[j], strict=True)]
        return [row[n:] for row in r]

    def tags(self, a: list[list[tuple[int, ...]]]) -> list[list[dict[str, Any]]]:
        return [[self.encode(x) for x in row] for row in a]


def _role_list(value: object, label: str) -> list[str]:
    if type(value) is not list or not 1 <= len(value) <= MAX_MATRIX:
        raise SemanticError(f"{label} requires bounded nonempty role list")
    names = [_name(x, label) for x in value]
    if len(set(names)) != len(names):
        raise SemanticError(f"{label} role labels must be unique")
    return names


def _finite(problem: dict[str, Any]) -> dict[str, Any]:
    if problem["domain"] != "finite_field":
        raise SemanticError("finite linear map requires exact finite_field domain")
    data = _exact_keys(problem["inputs"], {"representation", "field", "input_roles", "output_roles",
                                           "input_chart", "output_chart", "matrix"}, "finite linear map IR")
    desc = _exact_keys(data["field"], {"prime", "modulus"}, "field definition")
    f = _Field(desc["prime"], desc["modulus"])
    inputs = _role_list(data["input_roles"], "input")
    outputs = _role_list(data["output_roles"], "output")
    if set(problem["units"]) != set(inputs) | set(outputs):
        raise SemanticError("explicit dimensionless units required for all coordinate roles")
    if any(_unit(u) != ZERO_UNIT for u in problem["units"].values()):
        raise SemanticError("finite coordinate transform only admitted for dimensionless roles")
    a = f.matrix(data["matrix"], len(outputs), len(inputs))
    bi = f.matrix(data["input_chart"], len(inputs), len(inputs))
    bo = f.matrix(data["output_chart"], len(outputs), len(outputs))
    # Verify both charts invertible; rows are explicitly ordered semantic roles.
    fii = f.inverse_matrix(bi)
    f.inverse_matrix(bo)
    transformed = f.product(f.product(bo, a), fii)
    ins = sorted(inputs); outs = sorted(outputs)
    canonical_matrix = [[transformed[outputs.index(o)][inputs.index(i)] for i in ins] for o in outs]
    return {"schema": SEMANTIC_SCHEMA, "representation": "finite_linear_map",
            "context": _context(problem, {name: list(ZERO_UNIT) for name in sorted(set(ins) | set(outs))}),
            "field": desc, "input_roles": ins, "output_roles": outs,
            "matrix": f.tags(canonical_matrix)}


def semantic_form(obj: object) -> dict[str, Any]:
    """Strict R1 validation followed by a bounded supported mathematical normal form."""
    p = validate_problem(obj)
    data = p["inputs"]
    if type(data) is not dict:
        raise SemanticError("semantic IR requires an input object")
    rep = data.get("representation")
    try:
        if rep == "rational_polynomial":
            return _polynomial(p)
        if rep == "finite_linear_map":
            return _finite(p)
    except ContractError as exc:
        raise SemanticError(str(exc)) from exc
    raise SemanticError("unsupported semantic representation; no positive dedup verdict")


def semantic_id(obj: object) -> str:
    return content_id(semantic_form(obj))


def compare(left: object, right: object) -> dict[str, Any]:
    """Conservative exact dedup receipt, keeping separate syntactic identities."""
    try:
        a = validate_problem(left); b = validate_problem(right)
    except ContractError as exc:
        # Invalid R1 data receive no semantic key or accepted syntactic identity.
        return {"status": "UNRESOLVED", "syntactic_ids": [None, None], "semantic_ids": None,
                "same_syntax": False, "reason": f"invalid R1 contract: {exc}"}
    aid, bid = content_id(a), content_id(b)
    try:
        af, bf = semantic_form(a), semantic_form(b)
    except (ContractError, SemanticError) as exc:
        return {"status": "UNRESOLVED", "syntactic_ids": [aid, bid], "semantic_ids": None,
                "same_syntax": aid == bid, "reason": str(exc)}
    ah, bh = content_id(af), content_id(bf)
    # Compare complete normal forms, not only digests.
    equal = af == bf
    return {"status": "EXACT_EQUIVALENT" if equal else "NOT_EQUIVALENT_IN_CONTRACT",
            "syntactic_ids": [aid, bid], "semantic_ids": [ah, bh],
            "same_syntax": aid == bid, "context_equal": af["context"] == bf["context"],
            "reason": "exact supported normal form"}


# -------------------- Independent pinned repository verification --------------------
def _repo(repos: dict, slug: str) -> Path:
    raw = repos.get(slug, repos.get(f"psalmprax/{slug}"))
    if isinstance(raw, dict):
        raw = raw.get("path") or raw.get("root") or raw.get("directory")
    if raw is None:
        raise SemanticError(f"missing repository checkout: {slug}")
    root = Path(raw).resolve()
    if not root.is_dir():
        raise SemanticError(f"repository checkout unavailable: {slug}")
    return root


def _source(repo: Path, slug: str, rel: str) -> dict[str, Any]:
    f = repo / rel
    revision = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True, text=True).stdout.strip()
    return {"repository": f"psalmprax/{slug}", "revision": revision, "path": rel,
            "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}


def _scientia(repo: Path):
    # Package import may already be available; assert actual path matches chosen checkout.
    src = repo / "src"
    sys.path.insert(0, str(src))
    try:
        from scientia_x import verification
    finally:
        sys.path.remove(str(src))
    expected = (src / "scientia_x/verification.py").resolve()
    if Path(verification.__file__).resolve() != expected:
        raise SemanticError("SCIENTIA verifier import resolved to a different checkout")
    return verification.verify_polynomial_equivalence


def _scientia_ast(node: dict[str, Any], role: dict[str, str]) -> Any:
    op = node["op"]
    if op == "const":
        q = _fraction(node["value"])
        return ("div", ("const", q.numerator), ("const", q.denominator))
    if op == "var":
        return ("var", role[node["name"]])
    if op == "neg":
        return ("sub", ("const", 0), _scientia_ast(node["arg"], role))
    if op == "pow":
        out: Any = ("const", 1)
        for _ in range(node["exponent"]):
            out = ("mul", out, _scientia_ast(node["base"], role))
        return out
    return (op, _scientia_ast(node["left"], role), _scientia_ast(node["right"], role))


def _poly_independent(p: dict[str, Any], q: dict[str, Any], checker: Any) -> dict[str, Any]:
    # Call actual SCIENTIA source on original expression trees, not our normal forms.
    def adapt(x: dict[str, Any]) -> tuple[Any, list[str]]:
        v = x["inputs"]["variables"]
        role = {r["name"]: r["role"] for r in v}
        return _scientia_ast(x["inputs"]["expression"], role), sorted(role.values())
    a, roles = adapt(p); b, roles2 = adapt(q)
    if roles != roles2:
        raise SemanticError("independent polynomial comparison requires identical semantic roles")
    result = checker(a, b, variables=roles)
    return {"checker_id": result.checker_id, "status": result.status,
            "certificate_digest": result.certificate_digest}


def _apedp(repo: Path):
    path = repo / "apedp_dyn/omega_field_isotopy_certificate.py"
    spec = importlib.util.spec_from_file_location("_nexus_r2_apedp_isotopy", path)
    if spec is None or spec.loader is None:
        raise SemanticError("APEDP independent field checker missing")
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def _finite_independent(problem: dict[str, Any], form: dict[str, Any], checker: Any) -> dict[str, Any]:
    data = problem["inputs"]; desc = data["field"]
    if desc["prime"] != 2:
        raise SemanticError("APEDP binary certificate only admits characteristic two")
    d = len(desc["modulus"]) - 1
    pol = sum(int(c) << i for i, c in enumerate(desc["modulus"]))
    def packed(v: dict[str, Any]) -> int:
        return sum(int(c) << i for i, c in enumerate(v["coefficients"]))
    def columns(matrix: list[list[dict[str, Any]]]) -> list[int]:
        return [sum(checker.product(packed(row[j]), 1 << k, pol) << (d * i)
                    for i, row in enumerate(matrix))
                for j in range(len(matrix[0])) for k in range(d)]
    inroles = form["input_roles"]; outroles = form["output_roles"]
    bi = [data["input_chart"][data["input_roles"].index(r)] for r in inroles]
    bo = [data["output_chart"][data["output_roles"].index(r)] for r in outroles]
    ci, co, ca, cc = columns(bi), columns(bo), columns(data["matrix"]), columns(form["matrix"])
    if checker.rank(ci) != len(ci) or checker.rank(co) != len(co):
        raise SemanticError("APEDP independent binary chart rank failure")
    basis_equal = [checker.apply(co, x) == checker.apply(cc, checker.apply(ci, 1 << i))
                   for i, x in enumerate(ca)]
    count = 0; mismatches = 0
    if len(ca) <= 10:
        for x in range(1 << len(ca)):
            mismatches += checker.apply(co, checker.apply(ca, x)) != checker.apply(cc, checker.apply(ci, x))
            count += 1
    return {"checker": "apedp omega_field_isotopy_certificate.product/apply/rank",
            "basis_checks": len(basis_equal), "basis_mismatches": basis_equal.count(False),
            "actual_full_domain_checks": count, "full_domain_mismatches": mismatches,
            "analytical_binary_inputs": 1 << len(ca),
            "passed": all(basis_equal) and mismatches == 0}


# -------------------- Study fixtures --------------------
def _const(q: Fraction | int, unit: tuple[int, ...] = ZERO_UNIT) -> dict[str, Any]:
    q = Fraction(q)
    return {"op": "const", "value": rational(q.numerator, q.denominator), "unit": list(unit)}


def _var(name: str) -> dict[str, Any]:
    return {"op": "var", "name": name}


def _bin(op: str, left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    return {"op": op, "left": left, "right": right}


def _pow(base: dict[str, Any], power: int) -> dict[str, Any]:
    return {"op": "pow", "base": base, "exponent": power}


def _evaluate_literal(node: dict[str, Any], bindings: dict[str, Fraction]) -> Fraction:
    # Direct specimen evaluation, independent of coefficient expansion.
    op = node["op"]
    if op == "const":
        v = node["value"]
        return Fraction(v["numerator"], v["denominator"])
    if op == "var":
        return bindings[node["name"]]
    if op == "neg":
        return -_evaluate_literal(node["arg"], bindings)
    if op == "pow":
        return _evaluate_literal(node["base"], bindings) ** node["exponent"]
    a = _evaluate_literal(node["left"], bindings)
    b = _evaluate_literal(node["right"], bindings)
    if op == "add":
        return a+b
    if op == "sub":
        return a-b
    if op == "mul":
        return a*b
    if op == "div":
        return a/b
    raise SemanticError("literal evaluator unsupported op")


def _sum(items: list[dict[str, Any]]) -> dict[str, Any]:
    result = _const(0)
    for x in items:
        result = _bin("add", result, x)
    return result


def _poly_problem(bindings: list[tuple[str, str]], expression: dict[str, Any], src: dict[str, Any],
                  *, assumptions: list[str] | None = None, constraints: list[str] | None = None,
                  objective: str = "exact expression", units: dict[str, list[int]] | None = None,
                  output_unit: tuple[int, ...] = ZERO_UNIT) -> dict[str, Any]:
    return make_problem(domain="rational", inputs={"representation": "rational_polynomial",
        "variables": [{"name": n, "role": r} for n, r in bindings], "expression": expression,
        "output_unit": list(output_unit)}, objective=objective, assumptions=assumptions,
        constraints=constraints, units=units if units is not None else {n: [0]*7 for n, _ in bindings},
        provenance=[src])


def _finite_problem(f: _Field, a: list[list[tuple[int, ...]]],
                    bi: list[list[tuple[int, ...]]], bo: list[list[tuple[int, ...]]],
                    ins: list[str], outs: list[str], src: dict[str, Any]) -> dict[str, Any]:
    return make_problem(domain="finite_field", inputs={"representation": "finite_linear_map",
        "field": {"prime": f.p, "modulus": f.modulus}, "input_roles": ins, "output_roles": outs,
        "input_chart": f.tags(bi), "output_chart": f.tags(bo), "matrix": f.tags(a)},
        objective="exact linear transformation", assumptions=["explicit coordinate charts"],
        constraints=["same exact finite field"], units={r: [0]*7 for r in set(ins) | set(outs)},
        provenance=[src])


def _random_matrix(f: _Field, rng: random.Random, n: int, m: int) -> list[list[tuple[int, ...]]]:
    return [[tuple(rng.randrange(f.p) for _ in range(f.d)) for _ in range(m)] for _ in range(n)]


def _invertible(f: _Field, rng: random.Random, n: int) -> list[list[tuple[int, ...]]]:
    # Bounded deterministic construction using elementary row operations, no rejection loop.
    a = [[f.one if i == j else f.zero for j in range(n)] for i in range(n)]
    for _ in range(4*n):
        i, j = rng.sample(range(n), 2)
        q = tuple(rng.randrange(f.p) for _ in range(f.d))
        a[i] = [f.add(x, f.mul(q, y)) for x, y in zip(a[i], a[j], strict=True)]
    return a


def _clone(p: dict[str, Any]) -> dict[str, Any]:
    from axiom_loop.nexus.contract import parse_json
    return parse_json(canonical_bytes(p))


def _run_study(repos: dict) -> dict[str, Any]:
    """Execute frozen deterministic and fresh adversarial semantic dedup panels."""
    if type(repos) is not dict:
        raise TypeError("repos must be a dict")
    science = _repo(repos, "science"); scientia = _repo(repos, "non-neural-program-search")
    src_p = _source(scientia, "non-neural-program-search", "src/scientia_x/verification.py")
    src_f = _source(science, "science", "apedp_dyn/omega_field_isotopy_certificate.py")
    pv = _scientia(scientia); fv = _apedp(science)
    rng = random.Random(202701020901); rows: list[dict[str, Any]] = []

    def polynomial_case(name: str, a: dict[str, Any], b: dict[str, Any], expected: str,
                        oracle: str | None = None, extra: dict[str, Any] | None = None) -> None:
        result = compare(a, b)
        independent = _poly_independent(a, b, pv) if oracle is not None else None
        passed = result["status"] == expected and (independent is None or independent["status"] == oracle)
        if not passed:
            raise AssertionError((name, result, independent))
        rows.append({"case": name, "family": "rational_polynomial", "passed": passed,
                     "expected": expected, "comparison": result, "independent": independent,
                     "extra": extra or {}})

    # 32 new exact factored/expanded forms and independent semantic relabel controls.
    for i in range(32):
        a,b,c,d,e = [Fraction(rng.choice([x for x in range(-9,10) if x]), rng.randrange(1,8)) for _ in range(5)]
        roles = [f"r{i}_a", f"r{i}_b"]
        x,y = _var(f"x{i}"), _var(f"y{i}")
        u,v = _var(f"u{i}"), _var(f"v{i}")
        left = _bin("mul", _sum([_bin("mul",_const(a),x),_bin("mul",_const(b),y),_const(c)]),
                    _sum([_bin("mul",_const(d),x),_const(e)]))
        right = _sum([_bin("mul",_const(a*d),_pow(u,2)),
                      _bin("mul",_const(b*d),_bin("mul",u,v)),
                      _bin("mul",_const(c*d+a*e),u),_bin("mul",_const(b*e),v),_const(c*e)])
        p = _poly_problem([(f"x{i}",roles[0]),(f"y{i}",roles[1])],left,src_p)
        q = _poly_problem([(f"v{i}",roles[1]),(f"u{i}",roles[0])],right,src_f)
        polynomial_case(f"expanded-holdout-{i}",p,q,"EXACT_EQUIVALENT","VERIFIED_EQUIVALENT")
        # Explicit wrong role map, no alignment inferred from coefficient values.
        wrong = _poly_problem([(f"u{i}",roles[1]),(f"v{i}",roles[0])],right,src_f)
        polynomial_case(f"wrong-role-holdout-{i}",p,wrong,"NOT_EQUIVALENT_IN_CONTRACT","NOT_EQUIVALENT")

    # A symmetric polynomial really is invariant under the explicit role permutation;
    # reject neither representation merely because labels differ.
    sym_a=_poly_problem([("x","sym_a"),("y","sym_b")],
                        _bin("add",_pow(_var("x"),2),_pow(_var("y"),2)),src_p)
    sym_b=_poly_problem([("u","sym_b"),("v","sym_a")],
                        _bin("add",_pow(_var("u"),2),_pow(_var("v"),2)),src_f)
    polynomial_case("true-permutation-symmetry",sym_a,sym_b,"EXACT_EQUIVALENT","VERIFIED_EQUIVALENT")

    # Exact alias controls: same five training evaluation values, different polynomial.
    for i in range(12):
        name=f"x_alias{i}"; x=_var(name)
        base=_bin("add",_bin("mul",_const(i+1),x),_const(2-i))
        term=_const(1)
        for t in [-2,-1,0,1,2]:term=_bin("mul",term,_bin("sub",x,_const(t)))
        alias=_bin("add",base,term)
        p=_poly_problem([(name,"coordinate")],base,src_p)
        q=_poly_problem([(name,"coordinate")],alias,src_f)
        training=[-2,-1,0,1,2]
        same=all(_evaluate_literal(base,{name:Fraction(t)})==_evaluate_literal(alias,{name:Fraction(t)})for t in training)
        diff=_evaluate_literal(alias,{name:Fraction(3)})-_evaluate_literal(base,{name:Fraction(3)})
        assert same and diff==120
        polynomial_case(f"training-grid-alias-{i}",p,q,"NOT_EQUIVALENT_IN_CONTRACT","NOT_EQUIVALENT",
                        {"training_points":training,"actual_training_grid_checks":len(training),
                         "all_training_values_match":same,"heldout_point":3,"heldout_difference":rational(diff.numerator,diff.denominator)})

    base = _poly_problem([("x","a")],_var("x"),src_p)
    for key,value in [("objective","different objective"),("assumptions",["x positive"]),("constraints",["x nonzero"])]:
        other=_clone(base);other[key]=value
        polynomial_case("context-"+key,base,other,"NOT_EQUIVALENT_IN_CONTRACT","VERIFIED_EQUIVALENT")
    unit_base=_clone(base);unit_base["units"]["x"]=[1,0,0,0,0,0,0];unit_base["inputs"]["output_unit"]=[1,0,0,0,0,0,0]
    polynomial_case("context-dimension",base,unit_base,"NOT_EQUIVALENT_IN_CONTRACT","VERIFIED_EQUIVALENT")
    # Unsupported/ill-defined cases must remain unresolved, not equal or distinct.
    invalid=[]
    for name,expr in [
        ("cancelled-pole",_bin("div",_var("x"),_var("x"))),
        ("zero-denominator",_bin("div",_var("x"),_const(0))),
        ("negative-power",_pow(_var("x"),-1)),
        ("zero-zero",_pow(_const(0),0)),
        ("unknown-op",{"op":"sin","arg":_var("x")}),
        ("degree-budget",_pow(_var("x"),MAX_DEGREE+1)),
        ("undeclared-role",_var("y")),
        ("mismatched-dimension",_bin("add",_var("x"),_const(1,(1,0,0,0,0,0,0)))),
    ]:
        invalid.append((name,_poly_problem([("x","a")],expr,src_p)))
    duplicate=_poly_problem([("x","a"),("y","a")],_var("x"),src_p)
    invalid.append(("ambiguous-role",duplicate))
    for name,p in invalid:
        polynomial_case(name,base,p,"UNRESOLVED")

    # 32 chart pairs, characteristic-two independent actual basis and entire finite domains.
    for i in range(32):
        f=_Field(2,[1,1,1] if i%2==0 else [1,1,0,1])
        n=2 if i%4<2 else 3; m=2
        C=_random_matrix(f,rng,m,n)
        # Ensure unequal first two columns, so wrong input-role ordering is provably distinct.
        C[0][0]=f.one; C[0][1]=f.zero
        ins=[f"in{i}_{j}" for j in range(n)]; outs=[f"out{i}_{j}" for j in range(m)]
        I=[[f.one if j==k else f.zero for k in range(n)]for j in range(n)]
        O=[[f.one if j==k else f.zero for k in range(m)]for j in range(m)]
        p=_finite_problem(f,C,I,O,ins,outs,src_f)
        bi=_invertible(f,rng,n);bo=_invertible(f,rng,m)
        A=f.product(f.product(f.inverse_matrix(bo),C),bi)
        # Reorder semantic role lists and associated chart rows, keeping local A unchanged.
        ip=list(reversed(range(n)));op=list(reversed(range(m)))
        q=_finite_problem(f,A,[bi[j]for j in ip],[bo[j]for j in op],
                          [ins[j]for j in ip],[outs[j]for j in op],src_p)
        normal=semantic_form(p);comparison=compare(p,q)
        proof1=_finite_independent(p,normal,fv);proof2=_finite_independent(q,normal,fv)
        assert comparison["status"]=="EXACT_EQUIVALENT" and proof1["passed"] and proof2["passed"]
        rows.append({"case":f"finite-chart-holdout-{i}","family":"finite_linear_map","passed":True,
                     "expected":"EXACT_EQUIVALENT","comparison":comparison,"independent":[proof1,proof2]})
        # Swapped columns depend on n; force a known wrong role swap first two semantic roles.
        wrong=_clone(q)
        idx0=wrong["inputs"]["input_roles"].index(ins[0]);idx1=wrong["inputs"]["input_roles"].index(ins[1])
        wrong["inputs"]["input_roles"][idx0],wrong["inputs"]["input_roles"][idx1]=wrong["inputs"]["input_roles"][idx1],wrong["inputs"]["input_roles"][idx0]
        comparison=compare(p,wrong);proof=_finite_independent(wrong,normal,fv)
        assert comparison["status"]=="NOT_EQUIVALENT_IN_CONTRACT" and not proof["passed"]
        rows.append({"case":f"finite-wrong-role-{i}","family":"finite_linear_map","passed":True,
                     "expected":"NOT_EQUIVALENT_IN_CONTRACT","comparison":comparison,"independent":[proof]})

    # Singular, dimensionful, field-mismatch and unknown chart definitions fail closed.
    singular=_clone(p);singular["inputs"]["input_chart"][1]=singular["inputs"]["input_chart"][0]
    badunit=_clone(p);badunit["units"][ins[0]]=[1,0,0,0,0,0,0]
    badrol=_clone(p);badrol["inputs"]["input_roles"][1]=badrol["inputs"]["input_roles"][0]
    badfield=_clone(p);badfield["inputs"]["field"]={"prime":2,"modulus":[0,1]}
    for name,bad in [("singular-chart",singular),("dimensionful-chart",badunit),("repeated-role",badrol),("field-relabel",badfield)]:
        cmp=compare(p,bad);assert cmp["status"]=="UNRESOLVED"
        rows.append({"case":name,"family":"finite_linear_map","passed":True,"expected":"UNRESOLVED",
                     "comparison":cmp,"independent":[]})

    summary={"cases":len(rows),"passed":sum(r["passed"]for r in rows),
             "exact_equivalent":sum(r["comparison"]["status"]=="EXACT_EQUIVALENT"for r in rows),
             "different":sum(r["comparison"]["status"]=="NOT_EQUIVALENT_IN_CONTRACT"for r in rows),
             "unresolved":sum(r["comparison"]["status"]=="UNRESOLVED"for r in rows),
             "scientia_independent_checks":sum(bool(r.get("independent"))for r in rows if r["family"]=="rational_polynomial"),
             "apedp_basis_checks":sum(x["basis_checks"]for r in rows if r["family"]=="finite_linear_map"for x in r["independent"]),
             "apedp_actual_full_domain_checks":sum(x["actual_full_domain_checks"]for r in rows if r["family"]=="finite_linear_map"for x in r["independent"])}
    syntax=set(); semantics=set()
    for r in rows:
        cmp=r["comparison"]
        if cmp["semantic_ids"] is not None:
            syntax.update(cmp["syntactic_ids"]);semantics.update(cmp["semantic_ids"])
    summary["unique_supported_syntax_ids"]=len(syntax)
    summary["unique_supported_semantic_ids"]=len(semantics)
    summary["exact_semantic_duplicate_syntax_ids"]=len(syntax)-len(semantics)
    summary["equivalent_distinct_syntax_pairs"]=sum(r["comparison"]["status"]=="EXACT_EQUIVALENT" and not r["comparison"]["same_syntax"]for r in rows)
    from axiom_loop.nexus import contract as r1_contract
    summary["actual_alias_training_grid_evaluations"]=sum(r["extra"].get("actual_training_grid_checks",0)for r in rows if r["family"]=="rational_polynomial")
    result={"schema":"axiom-nexus/r2-semantic-study-1","passed":summary["cases"]==summary["passed"],
            "module_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "r1_contract_sha256":hashlib.sha256(Path(r1_contract.__file__).read_bytes()).hexdigest(),"scope":"supported bounded exact rational polynomial and supplied-chart finite linear map equivalence only; context exact tokens; no inferred relabel or universal proof",
            "seed":202701020901,"summary":summary,"sources":[src_p,src_f],"rows":rows}
    canonical_bytes(result)
    return result


def run_study(repos: dict) -> dict[str, Any]:
    """Public JSON-only runner with explicit fail-closed error status."""
    try:
        return _run_study(repos)
    except Exception as exc:  # no unverified fallback or fabricated success
        result = {"schema": "axiom-nexus/r2-semantic-study-1", "passed": False,
                  "scope": "study failed before complete source-backed validation",
                  "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  "sources": [], "error_type": type(exc).__name__,
                  "reason": "missing, malformed, or unsuccessful required study input; no dedup result admitted"}
        canonical_bytes(result)
        return result
