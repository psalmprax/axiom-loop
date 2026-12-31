"""AXIOM-NEXUS R1: exact, content-addressed cross-repository JSON contract.

Canonical bytes are UTF-8 JSON with sorted object keys, no insignificant whitespace,
no float, no implicit scalar conversion, NFC strings, and explicit exact scalar
tags. Verifier independence in a receipt is a *structural* requirement; linked
validation also binds the candidate producer, but does not attest execution.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

SCHEMA = "axiom-nexus/1"
DOMAINS = frozenset({
    "integer", "rational", "finite_field", "complex", "tensor", "geometry",
    "quantum", "program", "physical", "optimization", "symbolic", "mixed",
})
SCALAR_DOMAINS = frozenset({"integer", "rational", "finite_field", "complex"})
MAX_DEPTH = 64
MAX_INT_BITS = 4096
MAX_NODES = 200_000
MAX_FIELD_PRIME = 10**7
MAX_FIELD_DEGREE = 16
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_REVISION = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_REPO = re.compile(r"[a-z0-9][a-z0-9_.-]*/[a-z0-9][a-z0-9_.-]*\Z")
SOURCE_KEYS = frozenset({"repository", "revision", "path", "sha256"})


class ContractError(ValueError):
    """Malformed or ambiguous contract data."""


def _integer(value: object, label: str = "integer") -> int:
    if type(value) is not int:
        raise ContractError(f"{label} must be an exact JSON integer")
    if value.bit_length() > MAX_INT_BITS:
        raise ContractError(f"{label} exceeds {MAX_INT_BITS}-bit bound")
    return value


def _string(value: object, label: str = "string", *, nonempty: bool = False) -> str:
    if type(value) is not str:
        raise ContractError(f"{label} must be a JSON string")
    if nonempty and not value.strip():
        raise ContractError(f"{label} must not be empty")
    if unicodedata.normalize("NFC", value) != value:
        raise ContractError(f"{label} must already be NFC; no implicit normalization")
    if any(0xD800 <= ord(c) <= 0xDFFF for c in value):
        raise ContractError(f"{label} contains an invalid Unicode surrogate")
    return value


def canonical_bytes(obj: object) -> bytes:
    """Canonical JSON bytes. Exact JSON built-ins only; rejects floats and aliases."""
    nodes = 0
    active: set[int] = set()

    def walk(v: object, depth: int) -> None:
        nonlocal nodes
        nodes += 1
        if nodes > MAX_NODES or depth > MAX_DEPTH:
            raise ContractError("JSON structural resource bound exceeded")
        if v is None or type(v) is bool:
            return
        if type(v) is int:
            _integer(v)
            return
        if type(v) is str:
            _string(v)
            return
        if type(v) not in (dict, list):
            raise ContractError("only exact JSON types allowed (no float, tuple, or coercion)")
        ident = id(v)
        if ident in active:
            raise ContractError("cyclic JSON object")
        active.add(ident)
        try:
            if type(v) is dict:
                for key, value in v.items():
                    _string(key, "object key")
                    walk(value, depth + 1)
            else:
                for item in v:
                    walk(item, depth + 1)
        finally:
            active.remove(ident)

    walk(obj, 0)
    try:
        return json.dumps(
            obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ContractError("unrepresentable JSON") from exc


def content_id(obj: object) -> str:
    """Lowercase SHA-256 of canonical_bytes, with no mutable/excluded fields."""
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def parse_json(data: bytes | str, *, require_canonical: bool = True) -> object:
    """Strict JSON decoder: duplicate keys, floats and noncanonical bytes rejected."""
    if type(data) is bytes:
        try:
            text = data.decode("utf-8", "strict")
        except UnicodeError as exc:
            raise ContractError("invalid UTF-8") from exc
    elif type(data) is str:
        text = _string(data)
    else:
        raise ContractError("JSON input must be bytes or string")

    def pairs(items: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in items:
            if key in result:
                raise ContractError(f"duplicate JSON key {key!r}")
            result[key] = value
        return result

    def reject_number(value: str) -> object:
        raise ContractError(f"noninteger JSON number {value!r}")

    def parse_int(value: str) -> int:
        if len(value) > 1235:
            raise ContractError("JSON integer exceeds resource bound")
        return _integer(int(value))

    try:
        result = json.loads(
            text, object_pairs_hook=pairs, parse_float=reject_number,
            parse_constant=reject_number, parse_int=parse_int,
        )
        encoded = canonical_bytes(result)
        if require_canonical and text.encode("utf-8") != encoded:
            raise ContractError("JSON bytes are not canonical")
        return result
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ContractError("invalid JSON") from exc


def _object(value: object, keys: frozenset[str], label: str) -> dict[str, Any]:
    if type(value) is not dict or set(value) != keys:
        raise ContractError(f"{label} must have exactly {sorted(keys)}")
    return value


def _digest(value: object, label: str) -> str:
    value = _string(value, label)
    if not _HEX64.fullmatch(value):
        raise ContractError(f"{label} must be lowercase SHA-256")
    return value


def _list(value: object, label: str) -> list[Any]:
    if type(value) is not list:
        raise ContractError(f"{label} must be a list")
    return value


def _strlist(value: object, label: str) -> list[str]:
    result = [_string(item, label, nonempty=True) for item in _list(value, label)]
    if len(set(result)) != len(result):
        raise ContractError(f"{label} contains duplicate statements")
    return result


def integer(value: int) -> dict[str, Any]:
    return {"type": "integer", "value": _integer(value)}


def rational(numerator: int, denominator: int = 1) -> dict[str, Any]:
    """Explicit exact rational constructor; canonicalize sign and gcd."""
    n = _integer(numerator, "numerator")
    d = _integer(denominator, "denominator")
    if not d:
        raise ContractError("zero denominator")
    if d < 0:
        n, d = -n, -d
    gcd = math.gcd(n, d)
    return {"type": "rational", "numerator": n // gcd, "denominator": d // gcd}


def complex_rational(real: dict[str, Any], imag: dict[str, Any]) -> dict[str, Any]:
    """Explicit Q(i) scalar; both components must be tagged canonical rationals."""
    result = {"type": "complex", "real": real, "imag": imag}
    _validate_scalar(result)
    return _copy(result)


def _trim(p: list[int]) -> list[int]:
    while p and not p[-1]:
        p.pop()
    return p


def _prem(a: list[int], b: list[int], prime: int) -> list[int]:
    a = _trim(a.copy())
    b = _trim(b.copy())
    if not b:
        raise ContractError("polynomial division by zero")
    lead = pow(b[-1], -1, prime)
    while len(a) >= len(b):
        shift = len(a) - len(b)
        scale = a[-1] * lead % prime
        for i, x in enumerate(b):
            a[i + shift] = (a[i + shift] - scale * x) % prime
        _trim(a)
    return a


def _pmulmod(a: list[int], b: list[int], modulus: list[int], prime: int) -> list[int]:
    if not a or not b:
        return []
    product = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            product[i + j] = (product[i + j] + x * y) % prime
    return _prem(product, modulus, prime)


def _ppowmod(a: list[int], exponent: int, modulus: list[int], prime: int) -> list[int]:
    result = [1]
    while exponent:
        if exponent & 1:
            result = _pmulmod(result, a, modulus, prime)
        a = _pmulmod(a, a, modulus, prime)
        exponent >>= 1
    return result


def _pgcd(a: list[int], b: list[int], prime: int) -> list[int]:
    while b:
        a, b = b, _prem(a, b, prime)
    if not a:
        return []
    return [(x * pow(a[-1], -1, prime)) % prime for x in a]


@lru_cache(maxsize=256)
def _prime(p: int) -> bool:
    return 2 <= p <= MAX_FIELD_PRIME and all(p % x for x in range(2, math.isqrt(p) + 1))


@lru_cache(maxsize=256)
def _irreducible(p: int, modulus_tuple: tuple[int, ...]) -> bool:
    """Rabin finite-field irreducibility, exact within bounded degree/prime."""
    modulus = list(modulus_tuple)
    d = len(modulus) - 1
    if d == 1:
        return modulus == [0, 1]  # unique encoding for the prime field
    if not modulus[0]:
        return False
    prime_divisors = [r for r in range(2, d + 1) if d % r == 0 and _prime(r)]
    checks = {d // r for r in prime_divisors}
    x = [0, 1]
    v = x[:]
    for i in range(1, d + 1):
        v = _ppowmod(v, p, modulus, p)
        if i in checks:
            delta = v[:] + [0] * max(0, 2 - len(v))
            delta[1] = (delta[1] - 1) % p
            if len(_pgcd(modulus, _trim(delta), p)) != 1:
                return False
    return v == x


def finite_field(prime: int, modulus: list[int], coefficients: list[int]) -> dict[str, Any]:
    """Exact residue, coefficient order low-to-high. No implicit modulo reduction."""
    result = {"type": "finite_field", "prime": prime, "modulus": modulus,
              "coefficients": coefficients}
    _validate_scalar(result)
    return _copy(result)


def _validate_scalar(value: dict[str, Any]) -> None:
    typ = value.get("type")
    if typ == "integer":
        scalar = _object(value, frozenset({"type", "value"}), "integer")
        _integer(scalar["value"])
    elif typ == "rational":
        scalar = _object(value, frozenset({"type", "numerator", "denominator"}), "rational")
        n = _integer(scalar["numerator"], "numerator")
        d = _integer(scalar["denominator"], "denominator")
        if d <= 0 or math.gcd(n, d) != 1:
            raise ContractError("rational must have positive denominator and be reduced")
    elif typ == "complex":
        scalar = _object(value, frozenset({"type", "real", "imag"}), "complex")
        for part in ("real", "imag"):
            v = scalar[part]
            if type(v) is not dict or v.get("type") != "rational":
                raise ContractError("complex components must be tagged rationals")
            _validate_scalar(v)
    elif typ == "finite_field":
        scalar = _object(value, frozenset({"type", "prime", "modulus", "coefficients"}), "field")
        p = _integer(scalar["prime"], "field prime")
        if not _prime(p):
            raise ContractError("field prime is not a supported prime")
        modulus = [_integer(c, "modulus coefficient") for c in _list(scalar["modulus"], "modulus")]
        coeff = [_integer(c, "field coefficient") for c in _list(scalar["coefficients"], "coefficients")]
        degree = len(modulus) - 1
        if not 1 <= degree <= MAX_FIELD_DEGREE or len(coeff) != degree or modulus[-1] != 1:
            raise ContractError("field modulus must be monic; coefficients must have exact degree length")
        if any(c < 0 or c >= p for c in modulus + coeff):
            raise ContractError("field coefficients must be canonical residues")
        if not _irreducible(p, tuple(modulus)):
            raise ContractError("field modulus is not a supported irreducible polynomial")
    else:
        raise ContractError(f"unknown exact scalar type: {typ!r}")


def _payload(value: object, domain: str) -> None:
    """Tagged scalars anywhere in payload; unknown reserved 'type' tags rejected."""
    fields: set[tuple[int, tuple[int, ...]]] = set()

    def visit(v: object) -> None:
        if type(v) is dict:
            if "type" in v:
                _validate_scalar(v)
                typ = v["type"]
                if domain in SCALAR_DOMAINS and typ != domain:
                    raise ContractError("scalar tag does not match domain; explicit conversion required")
                if typ == "finite_field":
                    fields.add((v["prime"], tuple(v["modulus"])))
            else:
                for child in v.values():
                    visit(child)
        elif type(v) is list:
            for child in v:
                visit(child)

    canonical_bytes(value)
    visit(value)
    if domain == "finite_field" and len(fields) > 1:
        raise ContractError("mixing finite fields requires an explicit mixed-domain conversion")


def _copy(value: Any) -> Any:
    return parse_json(canonical_bytes(value))


def validate_source(value: object) -> dict[str, Any]:
    v = _object(value, SOURCE_KEYS, "source")
    repo = _string(v["repository"], "repository")
    if not _REPO.fullmatch(repo):
        raise ContractError("repository must be lowercase owner/name, not an alias or URL")
    revision = _string(v["revision"], "revision")
    if not _REVISION.fullmatch(revision):
        raise ContractError("revision must be full lowercase 40- or 64-hex commit")
    path = _string(v["path"], "source path", nonempty=True)
    if "\\" in path or any(x in ("", ".", "..") for x in path.split("/")) or any(ord(c) < 32 for c in path):
        raise ContractError("source path must be a normalized repository-relative POSIX path")
    _digest(v["sha256"], "source SHA-256")
    return _copy(v)


def _provenance(value: object) -> list[dict[str, Any]]:
    result = [validate_source(v) for v in _list(value, "provenance")]
    if not result:
        raise ContractError("provenance must not be empty")
    if len({content_id(v) for v in result}) != len(result):
        raise ContractError("duplicate provenance records")
    return result


def _domain(value: object) -> str:
    domain = _string(value, "domain")
    if domain not in DOMAINS:
        raise ContractError(f"unknown math domain: {domain!r}")
    return domain


def _units(value: object) -> None:
    # SI order: length, mass, time, electric current, temperature, amount, luminosity.
    if type(value) is not dict:
        raise ContractError("units must map variable names to seven SI dimension exponents")
    for name, vec in value.items():
        _string(name, "unit variable", nonempty=True)
        if type(vec) is not list or len(vec) != 7:
            raise ContractError("unit exponents must be seven exact integers")
        for exponent in vec:
            if not -64 <= _integer(exponent, "unit exponent") <= 64:
                raise ContractError("unit exponent outside supported bound")


def _envelope(obj: object, kind: str, keys: frozenset[str]) -> dict[str, Any]:
    canonical_bytes(obj)
    v = _object(obj, keys | {"schema", "kind"}, kind)
    if v["schema"] != SCHEMA or v["kind"] != kind:
        raise ContractError("unknown contract schema or envelope kind")
    return v


def validate_problem(obj: object) -> dict[str, Any]:
    v = _envelope(obj, "problem", frozenset({
        "domain", "inputs", "objective", "assumptions", "units", "constraints", "provenance"
    }))
    domain = _domain(v["domain"])
    _payload(v["inputs"], domain)
    _string(v["objective"], "objective", nonempty=True)
    _strlist(v["assumptions"], "assumptions")
    _strlist(v["constraints"], "constraints")
    _units(v["units"])
    _provenance(v["provenance"])
    return _copy(v)


def make_problem(*, domain: str, inputs: object, objective: str,
                 assumptions: list[str] | None = None, units: dict[str, list[int]] | None = None,
                 constraints: list[str] | None = None,
                 provenance: list[dict[str, Any]]) -> dict[str, Any]:
    return validate_problem({
        "schema": SCHEMA, "kind": "problem", "domain": domain, "inputs": inputs,
        "objective": objective, "assumptions": [] if assumptions is None else assumptions,
        "units": {} if units is None else units,
        "constraints": [] if constraints is None else constraints, "provenance": provenance,
    })


def validate_candidate(obj: object, problem: object | None = None) -> dict[str, Any]:
    v = _envelope(obj, "candidate", frozenset({
        "problem_id", "domain", "producer", "result", "assumptions", "provenance"
    }))
    _digest(v["problem_id"], "problem ID")
    domain = _domain(v["domain"])
    validate_source(v["producer"])
    _payload(v["result"], domain)
    _strlist(v["assumptions"], "assumptions")
    _provenance(v["provenance"])
    if problem is not None:
        p = validate_problem(problem)
        if v["problem_id"] != content_id(p):
            raise ContractError("candidate linked to different problem content")
        if v["domain"] != p["domain"] or v["assumptions"] != p["assumptions"]:
            raise ContractError("candidate domain or assumptions differ from linked problem")
        if domain == "finite_field":
            _payload([p["inputs"], v["result"]], domain)
    return _copy(v)


def make_candidate(problem: object, *, producer: dict[str, Any], result: object,
                   provenance: list[dict[str, Any]], assumptions: list[str] | None = None) -> dict[str, Any]:
    p = validate_problem(problem)
    return validate_candidate({
        "schema": SCHEMA, "kind": "candidate", "problem_id": content_id(p),
        "domain": p["domain"], "producer": producer, "result": result,
        "assumptions": p["assumptions"] if assumptions is None else assumptions,
        "provenance": provenance,
    }, p)


def validate_receipt(obj: object, problem: object | None = None,
                     candidate: object | None = None) -> dict[str, Any]:
    v = _envelope(obj, "receipt", frozenset({
        "problem_id", "candidate_id", "producer", "verifier", "status",
        "checks", "provenance", "reason",
    }))
    _digest(v["problem_id"], "problem ID")
    _digest(v["candidate_id"], "candidate ID")
    producer = validate_source(v["producer"])
    verifier = validate_source(v["verifier"])
    if producer["repository"] == verifier["repository"] or producer["sha256"] == verifier["sha256"]:
        raise ContractError("verifier must come from distinct repository and distinct implementation bytes")
    status = _string(v["status"], "status")
    if status not in {"pass", "fail", "refused"}:
        raise ContractError("unknown receipt status")
    names: set[str] = set()
    outcomes: list[bool] = []
    for check in _list(v["checks"], "checks"):
        item = _object(check, frozenset({"name", "passed", "evidence"}), "check")
        name = _string(item["name"], "check name", nonempty=True)
        if name in names:
            raise ContractError("duplicate check name")
        names.add(name)
        if type(item["passed"]) is not bool:
            raise ContractError("check passed flag must be boolean")
        outcomes.append(item["passed"])
        _payload(item["evidence"], "mixed")
    if status == "pass" and (not outcomes or not all(outcomes)):
        raise ContractError("passing receipt requires nonempty all-passing checks")
    if status == "fail" and (not outcomes or all(outcomes)):
        raise ContractError("failing receipt requires at least one failed check")
    if status == "refused":
        _string(v["reason"], "refusal reason", nonempty=True)
    elif status == "pass" and v["reason"] is not None:
        raise ContractError("passing receipt must not carry a refusal reason")
    elif v["reason"] is not None:
        _string(v["reason"], "reason", nonempty=True)
    _provenance(v["provenance"])
    if problem is not None:
        p = validate_problem(problem)
        if v["problem_id"] != content_id(p):
            raise ContractError("receipt linked to different problem content")
    if candidate is not None:
        c = validate_candidate(candidate, problem)
        if (v["candidate_id"] != content_id(c) or v["problem_id"] != c["problem_id"]
                or v["producer"] != c["producer"]):
            raise ContractError("receipt candidate/producer link mismatch")
    return _copy(v)


def make_receipt(problem: object, candidate: object, *, verifier: dict[str, Any],
                 status: str, checks: list[dict[str, Any]], provenance: list[dict[str, Any]],
                 reason: str | None = None) -> dict[str, Any]:
    p = validate_problem(problem)
    c = validate_candidate(candidate, p)
    return validate_receipt({
        "schema": SCHEMA, "kind": "receipt", "problem_id": content_id(p),
        "candidate_id": content_id(c), "producer": c["producer"], "verifier": verifier,
        "status": status, "checks": checks, "provenance": provenance, "reason": reason,
    }, p, c)


def _fixture_source(repo: str, token: str) -> dict[str, Any]:
    # Explicit synthetic test identities, not repository provenance claims.
    return {"repository": f"psalmprax/{repo}", "revision": hashlib.sha1(token.encode()).hexdigest(),
            "path": "tests/nexus_fixture.py", "sha256": hashlib.sha256(token.encode()).hexdigest()}


def _rejected(fn: Any) -> str:
    try:
        fn()
    except ContractError as exc:
        return str(exc)
    raise AssertionError("invalid contract was accepted")


def _case(unit_id: int) -> tuple[str, dict[str, Any]]:
    producer = _fixture_source("axiom-loop", "fixture-producer")
    verifier = _fixture_source("science", "fixture-verifier")
    p = make_problem(domain="rational", inputs={"x": rational(2, 3)}, objective="double x",
                     assumptions=["exact arithmetic"], units={"x": [0] * 7},
                     constraints=["denominator positive"], provenance=[producer])
    c = make_candidate(p, producer=producer, result={"y": rational(4, 3)}, provenance=[producer])
    check = {"name": "exact two-thirds doubled", "passed": True, "evidence": rational(4, 3)}
    r = make_receipt(p, c, verifier=verifier, status="pass", checks=[check], provenance=[verifier])
    if unit_id == 1:
        a, b = {"z": [1, True, None], "a": "é"}, {"a": "é", "z": [1, True, None]}
        expected = '{"a":"é","z":[1,true,null]}'.encode()
        assert canonical_bytes(a) == canonical_bytes(b) == expected
        return "canonical JSON independent of insertion order, exact UTF-8", {"bytes": expected.decode(), "sha256": content_id(a)}
    if unit_id == 2:
        invalid = [1.0, float("nan"), float("inf"), {"x": (1,)}, {1: "x"}, {"x": "e\u0301"}]
        errors = [_rejected(lambda v=v: canonical_bytes(v)) for v in invalid]
        errors += [_rejected(lambda: parse_json(b'{"x":1,"x":2}')),
                   _rejected(lambda: parse_json(b'{"x":1.0}'))]
        return "floats, ambiguous JSON and duplicate keys refused", {"rejections": errors}
    if unit_id == 3:
        n = integer(2**1024 + 17)
        q = rational(-6, -8)
        assert q == {"type": "rational", "numerator": 3, "denominator": 4}
        assert parse_json(canonical_bytes(n)) == n
        errors = [_rejected(lambda: integer(True)), _rejected(lambda: rational(1, 0))]
        bad = _copy(p); bad["inputs"] = {"x": {"type": "rational", "numerator": 6, "denominator": 8}}
        errors.append(_rejected(lambda: validate_problem(bad)))
        return "large integers exact; rational canonicalization explicit", {"integer_bits": n["value"].bit_length(), "rational": q, "rejections": errors}
    if unit_id == 4:
        f = finite_field(2, [1, 1, 1], [1, 0])
        assert finite_field(7, [0, 1], [6])["coefficients"] == [6]
        errors = [_rejected(lambda: finite_field(4, [0, 1], [1])),
                  _rejected(lambda: finite_field(2, [1, 0, 1], [1, 0])),
                  _rejected(lambda: finite_field(2, [1, 1, 1], [2, 0]))]
        return "prime and extension field residues exact, reducible or invalid refused", {"field": f, "rejections": errors}
    if unit_id == 5:
        z = complex_rational(rational(1, 3), rational(-2, 5))
        assert z["imag"]["numerator"] == -2
        return "Gaussian rationals preserve independent exact parts", {"value": z, "rejection": _rejected(lambda: complex_rational(integer(1), rational(0)))}
    if unit_id == 6:
        extra = _copy(p); extra["unknown"] = 1
        missing = _copy(p); del missing["units"]
        bad_version = _copy(p); bad_version["schema"] = "axiom-nexus/999"
        return "problem required keys and version are strict", {"rejections": [_rejected(lambda: validate_problem(v)) for v in (extra, missing, bad_version)]}
    if unit_id == 7:
        mismatch = _copy(p); mismatch["inputs"] = {"x": integer(1)}
        unknown = _copy(p); unknown["domain"] = "my-field"
        field_p = make_problem(domain="finite_field", inputs=finite_field(2, [1, 1, 1], [0, 1]),
                               objective="square", provenance=[producer])
        errs = [_rejected(lambda: validate_problem(v)) for v in (mismatch, unknown)]
        errs.append(_rejected(lambda: make_candidate(field_p, producer=producer, result=finite_field(3, [0, 1], [2]), provenance=[producer])))
        return "domain and explicit field identity enforced", {"rejections": errs}
    if unit_id == 8:
        bad = _copy(p); bad["units"] = {"x": "cm"}
        short = _copy(p); short["units"] = {"x": [1, 0]}
        return "SI dimensions explicit and no ambiguous unit conversion", {"valid_units": p["units"], "rejections": [_rejected(lambda: validate_problem(v)) for v in (bad, short)]}
    if unit_id == 9:
        dup = _copy(p); dup["constraints"] *= 2
        mine = _copy(c); mine["assumptions"] = []
        return "duplicate constraints and changed assumptions refused", {"rejections": [_rejected(lambda: validate_problem(dup)), _rejected(lambda: validate_candidate(mine, p))]}
    if unit_id == 10:
        short = dict(producer, revision="abcdef")
        outside = dict(producer, path="../private")
        alias = dict(producer, repository="AXIOM-LOOP")
        return "full revision, canonical repository and relative path required", {"rejections": [_rejected(lambda: validate_source(v)) for v in (short, outside, alias)]}
    if unit_id == 11:
        changed = _copy(p); changed["objective"] = "triple x"
        return "candidate content link binds objective and all fields", {"original_id": content_id(p), "changed_id": content_id(changed), "rejection": _rejected(lambda: validate_candidate(c, changed))}
    if unit_id == 12:
        same_repo = dict(verifier, repository=producer["repository"])
        same_impl = dict(verifier, sha256=producer["sha256"])
        bad1 = _copy(r); bad1["verifier"] = same_repo
        bad2 = _copy(r); bad2["verifier"] = same_impl
        return "self-verification and identical implementation bytes refused", {"rejections": [_rejected(lambda: validate_receipt(v, p, c)) for v in (bad1, bad2)]}
    if unit_id == 13:
        changed = _copy(c); changed["result"] = rational(9, 8)
        fake = _copy(r); fake["producer"] = _fixture_source("axiom-gtc", "impostor")
        return "linked receipt authenticates candidate content and producer identity structurally", {"rejections": [_rejected(lambda: validate_receipt(r, p, changed)), _rejected(lambda: validate_receipt(fake, p, c))]}
    if unit_id == 14:
        bad = _copy(r); bad["checks"][0]["passed"] = False
        refused = make_receipt(p, c, verifier=verifier, status="refused", checks=[], provenance=[verifier], reason="missing independent oracle")
        fail = make_receipt(p, c, verifier=verifier, status="fail", checks=[dict(check, passed=False)], provenance=[verifier])
        return "pass/fail/refusal remain distinct and check-consistent", {"statuses": [r["status"], fail["status"], refused["status"]], "rejection": _rejected(lambda: validate_receipt(bad, p, c))}
    if unit_id == 15:
        changed = _copy(c); changed["result"]["y"] = rational(5, 3)
        assert content_id(c) != content_id(changed)
        assert content_id(c) == content_id(parse_json(canonical_bytes(c)))
        return "roundtrip stable, single-value tamper changes ID", {"old_id": content_id(c), "new_id": content_id(changed)}
    if unit_id == 16:
        from fractions import Fraction
        x = p["inputs"]["x"]
        actual = Fraction(x["numerator"], x["denominator"]) * 2
        y = c["result"]["y"]
        assert actual == Fraction(y["numerator"], y["denominator"])
        assert validate_receipt(parse_json(canonical_bytes(r)), p, c) == r
        return "bounded end-to-end typed rational case, exact independent check and receipt binding", {"problem_id": content_id(p), "candidate_id": content_id(c), "receipt_id": content_id(r), "exact_result": y}
    raise ValueError(f"unit {unit_id} is outside track A (1–16)")


def run_case(unit_id: int, repos: dict) -> dict[str, Any]:
    """Run one distinct track-A contract check; no remote calls or claimed native tests."""
    if type(unit_id) is not int or not 1 <= unit_id <= 16:
        raise ValueError("track A provides units 1–16")
    if type(repos) is not dict:
        raise TypeError("repos must be a mapping dictionary")
    source = {"repository": "psalmprax/axiom-loop", "path": "axiom_loop/nexus/contract.py",
              "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "scope": "local R1 implementation, not a published revision"}
    expected = "track-A contract executable check"
    try:
        expected, observed = _case(unit_id)
        return {"unit_id": unit_id, "passed": True, "observed": observed,
                "expected": expected, "scope": "exact bounded contract fixture; no native or repository integration claim",
                "sources": [source]}
    except Exception as exc:
        return {"unit_id": unit_id, "passed": False, "observed": {"error": f"{type(exc).__name__}: {exc}"},
                "expected": expected, "scope": "exact bounded contract fixture; no native or repository integration claim",
                "sources": [source]}
