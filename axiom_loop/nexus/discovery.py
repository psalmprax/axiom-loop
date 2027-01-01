"""AXIOM-NEXUS track E, actual SCIENTIA-X proposals and independent APEDP gates.

The fixed synthetic truth/holdout panels are deliberately not passed to the proposer.
All admission is conditional on exact APEDP certificates and withheld semantics.
No repository writes, model training, global law discovery, or performance claims.
"""
from __future__ import annotations

import copy
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import random
import subprocess
import sys
from functools import lru_cache
from typing import Any

PINS = {
    "non-neural-program-search": "e7ea2c7980ba1a5fe3870c3f57b2158ebc36cab7",
    "science": "c21bfb37d480104425bac447fd7571a894779f3b",
}
ROOT = Path(__file__).resolve().parents[1]
FIELDS = {12: 4179, 24: 16777243, 2: 7}
ASSUMPTIONS = [
    "Synthetic exact finite cases, not unrestricted scientific laws",
    "Candidate generation never receives frozen holdout labels",
    "Proof is checked by independently implemented APEDP stage code",
]
DIMLESS = [0] * 7
FROZEN_PANELS_SHA256 = "6f46d2b845a2856b44c5d0e902a6a4d7937772fcbd0593f5a9b5ce72b7d674ab"

def _json(x: Any) -> Any:
    if type(x) in (str, int, bool) or x is None:
        return x
    if isinstance(x, (tuple, list)):
        return [_json(v) for v in x]
    if type(x) is dict:
        if any(type(k) is not str for k in x):
            raise TypeError("non-JSON key")
        return {k: _json(v) for k, v in x.items()}
    raise TypeError(f"non-JSON value: {type(x)}")

def _digest(obj: Any) -> str:
    return hashlib.sha256(json.dumps(_json(obj), sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

@lru_cache(maxsize=1)
def _contract():
    from . import contract
    return contract


def _git(path: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(path), *args], stderr=subprocess.DEVNULL)

class Sources:
    def __init__(self, repos: dict):
        self.roots = {}
        for slug, sha in PINS.items():
            raw = repos[slug]
            if isinstance(raw, dict):
                raw = raw["path"]
            path = Path(raw).resolve()
            if _git(path, "rev-parse", "HEAD").decode().strip() != sha:
                raise RuntimeError(f"wrong pinned stage HEAD for {slug}")
            self.roots[slug] = path
        for path in (self.roots["science"], self.roots["non-neural-program-search"] / "src"):
            if str(path) not in sys.path:
                sys.path.insert(0, str(path))

    def load(self, slug: str, module: str):
        root = self.roots[slug]
        pre = "src/" if slug == "non-neural-program-search" else ""
        rel = pre + module.replace(".", "/") + ".py"
        path = root / rel
        raw = path.read_bytes()
        if raw != _git(root, "show", f"{PINS[slug]}:{rel}"):
            raise RuntimeError(f"modified source {slug}:{rel}")
        mod = importlib.import_module(module)
        if Path(mod.__file__).resolve() != path.resolve():
            # Fail rather than silently verifying a module from the wrong checkout.
            raise RuntimeError(f"loaded module outside requested checkout: {module}")
        source = {
            "repository": f"psalmprax/{slug}",
            "revision": PINS[slug],
            "path": rel,
            "sha256": hashlib.sha256(raw).hexdigest(),
        }
        return mod, source

def _mul(a: int, b: int, modulus: int) -> int:
    """Fixture oracle independently implements shift/reduce, not APEDP long division."""
    out = 0
    limit = 1 << (modulus.bit_length() - 1)
    while b:
        if b & 1:
            out ^= a
        b >>= 1
        a <<= 1
        if a & limit:
            a ^= modulus
    return out

def _xor(values):
    out = 0
    for v in values:
        out ^= v
    return out

def _linear(cols, word):
    return _xor(c for i, c in enumerate(cols) if word >> i & 1)

def _truth_model(n: int, chart: int):
    p = FIELDS[n]
    frames = []
    for axis in range(3):
        cols = [1 << i for i in range(n)]
        if chart:
            rng = random.Random(912000 + 101 * chart + axis)
            for _ in range(3 * n):
                i, j = rng.sample(range(n), 2)
                cols[i] ^= cols[j]
        frames.append(cols)
    L, R, O = frames
    def truth(a, b):
        return _linear(O, _mul(_linear(L, a), _linear(R, b), p))
    tensor = [[truth(1 << i, 1 << j) for j in range(n)] for i in range(n)]
    return truth, tensor

def _frozen_pairs(n: int, unit_id: int):
    # This schedule is fixed by unit ID and independent of proposer output.
    m = (1 << n) - 1
    base = [(0, 3), (3, 0), (3, 3), (7, 11), (17, 31), (183, 405),
            (2526, 857), (1365, 2730), (m, m - 1), (m - 1, m),
            (m ^ (1 << (n - 2)), (1 << (n - 1)) + 3),
            ((unit_id * 181 + 29) & m, (unit_id * 233 + 13) & m)]
    # For GF4 retain all distinct non-basis pairs and zero controls.
    return sorted({(a & m, b & m) for a, b in base})

def _field_panel(truth, n, unit_id):
    return [[a, b, truth(a, b)] for a, b in _frozen_pairs(n, unit_id)]

@lru_cache(maxsize=1)
def _frozen_records():
    raw=(Path(__file__).parent/"holdout-panels.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=FROZEN_PANELS_SHA256:
        raise RuntimeError("holdout fixture content commitment mismatch")
    records=json.loads(raw)
    if set(records)!={str(i)for i in range(69,85)}:
        raise RuntimeError("holdout fixture coverage")
    for item in records.values():
        if _digest(item["panel"])!=item["commitment"]:
            raise RuntimeError("holdout block commitment")
    return records

def _heldout(unit, truth=None, n=None):
    panel=copy.deepcopy(_frozen_records()[str(unit)]["panel"])
    if truth is not None and panel!=_field_panel(truth,n,unit):
        raise RuntimeError("frozen holdout contradicts independent fixture oracle")
    return panel

def _field_prediction(ap, c, a, b):
    return ap.apply(c["poly_to_out"], ap.product(
        ap.apply(c["left_to_poly"], a), ap.apply(c["right_to_poly"], b), c["polynomial"]))

def _term_prediction(terms, a, b):
    return _xor(c for x, y, c in terms if (x & a).bit_count() & (y & b).bit_count() & 1)

def _check(name, passed, evidence):
    return {"name": name, "passed": bool(passed), "evidence": _json(evidence)}

def _finish(unit, title, source, verifier, extra_sources, inputs, payload, checks,
            expected_status, expected_error=None, observed_error=None, units=None):
    contract = _contract()
    all_sources = [source, verifier]
    for s in extra_sources:
        if s not in all_sources:
            all_sources.append(s)
    problem = contract.make_problem(
        domain="mixed", inputs=_json(inputs), objective=title,
        assumptions=ASSUMPTIONS,
        units=units or {"field_word": DIMLESS}, constraints=["Bounded exact scope; fail closed"],
        provenance=[source],
    )
    candidate = contract.make_candidate(problem, producer=source, result=_json(payload),
                                        assumptions=problem["assumptions"], provenance=[source])
    status = "pass" if all(c["passed"] for c in checks) else "fail"
    reason = observed_error or ("One or more independent checks failed" if status == "fail" else None)
    receipt = contract.make_receipt(problem, candidate, verifier=verifier, status=status,
                                    checks=checks, provenance=[verifier] + [s for s in extra_sources if s["repository"] == verifier["repository"]],
                                    reason=reason)
    contract.validate_problem(contract.parse_json(contract.canonical_bytes(problem)))
    contract.validate_candidate(contract.parse_json(contract.canonical_bytes(candidate)), problem)
    contract.validate_receipt(contract.parse_json(contract.canonical_bytes(receipt)), problem, candidate)
    expected_checks = {c["name"]: True for c in checks}
    if expected_status=="fail":
        if unit==84:
            expected_checks={"scientia_training_completeness":True,
                             "scientia_disjoint_holdout":False,
                             "apedp_exact_law_equivalence":False,
                             "apedp_scalar_holdout":False}
        else:
            expected_checks={c["name"]:False for c in checks}
    check_match = {c["name"]:c["passed"]for c in checks}==expected_checks
    passed = status == expected_status and check_match and (expected_error is None or observed_error == expected_error)
    return {
        "unit_id": unit, "passed": passed,
        "observed": {"status": status, "checks": checks, "error": observed_error},
        "expected": {"status": expected_status, "error": expected_error, "checks": expected_checks},
        "scope": title,
        "sources": all_sources,
        "problem": problem, "candidate": candidate, "receipt": receipt,
    }

def _field_case(unit, src: Sources):
    iso, iso_s = src.load("non-neural-program-search", "scientia_x.omega_field_isotopy")
    ap, ap_s = src.load("science", "apedp_dyn.omega_field_isotopy_certificate")
    n, chart = ((24, 0) if unit == 71 else (12, 1 if unit == 70 else 0))
    truth, T = _truth_model(n, chart)
    panel = _heldout(unit, truth, n)
    c = iso.discover(T)
    original = copy.deepcopy(c)
    expected, error = "pass", None
    if unit == 72:
        # Semantic mutation, not a purported SCIENTIA output.
        c["left_to_poly"][0] ^= c["left_to_poly"][1]
        expected, error = "fail", "tensor mismatch"
    inputs = {"degree": n, "tensor": T, "holdout_commitment": _digest(panel)}
    payload = {"scientia_proposal": original, "submitted_certificate": c,
               "negative_control": "alter_invertible_coordinate" if unit == 72 else None}
    try:
        v = ap.verify(T, c)
        cks = [_check("apedp_exact_basis_and_irreducibility", v["basis_pairs"] == n*n, v),
               _check("frozen_holdout", all(_field_prediction(ap,c,a,b)==z for a,b,z in panel),
                      {"pairs": len(panel), "commitment": _digest(panel)})]
        observed_error = None
    except ValueError as exc:
        observed_error = str(exc)
        cks = [_check("apedp_exact_basis_and_irreducibility", False, {"error": observed_error})]
    return _finish(unit, f"Field isotopy n={n}, chart={chart}, " + ("tamper refusal" if unit==72 else "exact recovery"),
                   iso_s, ap_s, [], inputs, payload, cks, expected, error, observed_error)

def _repair_case(unit, src: Sources):
    pr, pr_s = src.load("non-neural-program-search", "scientia_x.omega_field_rectification")
    iso, iso_s = src.load("non-neural-program-search", "scientia_x.omega_field_isotopy")
    ap, ap_s = src.load("science", "apedp_dyn.omega_rectification_certificate")
    vfield, vf_s = src.load("science", "apedp_dyn.omega_field_isotopy_certificate")
    truth, T = _truth_model(12, 0)
    panel = _heldout(unit,truth,12)
    O = copy.deepcopy(T)
    edits = [(3,5,7)] + ([(8,9,13)] if unit==74 else [])
    for i,j,z in edits:
        O[i][j] ^= z
    cap = len(edits)
    r = pr.repair(O, attempts=16, max_edits=cap, seed=120+cap)
    submitted_cap = 0 if unit==75 else cap
    inputs = {"observed_tensor": O, "allowed_edits": submitted_cap, "holdout_commitment": _digest(panel)}
    payload = {"scientia_proposal": r, "negative_control": "stricter_admission_budget" if unit==75 else None}
    try:
        v = ap.verify_repair(O,r,submitted_cap)
        c = r["certificate"]
        cks = [_check("apedp_exact_repair", v["basis_pairs"]==144, {"basis_pairs":v["basis_pairs"],"edit_count":v["edit_count"]}),
               _check("recovered_truth", v["tensor"]==T, {"tensor_sha256":_digest(v["tensor"])}),
               _check("frozen_holdout", all(_field_prediction(vfield,c,a,b)==z for a,b,z in panel), {"pairs":len(panel),"commitment":_digest(panel)})]
        observed_error=None
    except ValueError as exc:
        observed_error=str(exc)
        cks=[_check("apedp_exact_repair",False,{"error":observed_error})]
    return _finish(unit, f"Field rectification with {cap} observed defects" + (" over-budget gate" if unit==75 else ""), pr_s, ap_s,
                   [iso_s,vf_s], inputs, payload, cks, "fail" if unit==75 else "pass", "edit budget" if unit==75 else None, observed_error)

def _completion_case(unit, src: Sources):
    pr, pr_s = src.load("non-neural-program-search", "scientia_x.omega_partial_field")
    iso, iso_s = src.load("non-neural-program-search", "scientia_x.omega_field_isotopy")
    rect, rect_s = src.load("non-neural-program-search", "scientia_x.omega_field_rectification")
    ap, ap_s = src.load("science", "apedp_dyn.omega_partial_field_certificate")
    vfield, vf_s = src.load("science", "apedp_dyn.omega_field_isotopy_certificate")
    truth, T = _truth_model(12,0)
    panel = _heldout(unit,truth,12)
    holes = [(3,5)] + ([(8,9),(10,4)] if unit!=76 else [])
    O = copy.deepcopy(T)
    for i,j in holes:
        O[i][j]=None
    r = pr.complete(O,attempts=64,max_edits=0,seed=220+len(holes))
    original=copy.deepcopy(r)
    if unit==78:
        # Lie about observed edits. The verifier recomputes exact residuals.
        r["edits"]=[[0,0,O[0][0],O[0][0]^1]]
    inputs={"observed_tensor":O,"allowed_edits":0,"holdout_commitment":_digest(panel),"erased_entries":len(holes)}
    payload={"scientia_proposal":original,"submitted_completion":r,"negative_control":"fabricated_residual" if unit==78 else None}
    try:
        v=ap.verify_completion(O,r,0);c=r["certificate"]
        cks=[_check("apedp_exact_completion",v["basis_pairs"]==144 and v["erased_entries"]==len(holes),
                    {"basis_pairs":v["basis_pairs"],"observed_edits":v["observed_edits"],"erased_entries":v["erased_entries"]}),
             _check("hidden_entries",all(v["tensor"][i][j]==T[i][j] for i,j in holes),{"erased_entries":len(holes)}),
             _check("frozen_holdout",all(_field_prediction(vfield,c,a,b)==z for a,b,z in panel),{"pairs":len(panel),"commitment":_digest(panel)})]
        observed_error=None
    except ValueError as exc:
        observed_error=str(exc);cks=[_check("apedp_exact_completion",False,{"error":observed_error})]
    return _finish(unit,f"Field completion: {len(holes)} hidden cells"+(" fabricated residual" if unit==78 else ""),pr_s,ap_s,
                   [iso_s,rect_s,vf_s],inputs,payload,cks,"fail" if unit==78 else "pass","observed residual" if unit==78 else None,observed_error)

def _rank_case(unit, src: Sources):
    search, search_s=src.load("non-neural-program-search","scientia_x.omega_ir_field_search")
    ap, ap_s=src.load("science","apedp_dyn.omega_field_isotopy_certificate")
    extras=[]
    n = 2 if unit==81 else 12
    truth,T=_truth_model(n,0);panel=_heldout(unit,truth,n)
    if unit==81:
        eq,source=src.load("non-neural-program-search","scientia_x.omega_ir_equalities")
        extras=[search_s]
        initial=[(2,1,3),(3,1,3),(2,2,1),(3,3,2)]
        proposed=eq.saturate(initial,limit=256)
        terms=list(proposed["terms"])
        inputs={"tensor":T,"initial_terms":initial,"saturation_limit":256,"holdout_commitment":_digest(panel)}
        title="Equality saturation of redundant GF4 tensor"
    else:
        source=search_s
        proposed=next(search.gf4_candidates(generators=1) if unit==80 else search.candidates(generators=1))
        terms=list(proposed["terms"])
        inputs={"tensor":T,"generator_budget":1,"holdout_commitment":_digest(panel)}
        title="GF4 CRT field tensor" if unit==80 else "GF8 projective field tensor"
    if unit==82:
        terms=terms[1:]
        title+=" omitted-term refusal"
    expected_rank=3 if unit==81 else 42
    payload={"scientia_proposal":proposed,"submitted_terms":terms,"negative_control":"omit_required_product" if unit==82 else None}
    try:
        v=ap.verify_terms(T,terms);observed_error=None
        cks=[_check("apedp_exact_tensor",v["basis_pairs"]==n*n,v),
             _check("claimed_rank",v["rank"]==expected_rank,{"rank":v["rank"],"expected":expected_rank}),
             _check("frozen_holdout",all(_term_prediction(terms,a,b)==z for a,b,z in panel),{"pairs":len(panel),"commitment":_digest(panel)})]
    except ValueError as exc:
        observed_error=str(exc);cks=[_check("apedp_exact_tensor",False,{"error":observed_error})]
    return _finish(unit,title,source,ap_s,extras,inputs,payload,cks,"fail" if unit==82 else "pass","decomposition mismatch" if unit==82 else None,observed_error)

def _poly_text(record):
    terms=[]
    for exps,c in record:
        factors=[f"({c})"]
        for i,k in enumerate(exps):
            if k:
                factors.append(f"x{i}" if k==1 else f"x{i}**{k}")
        terms.append("*".join(factors))
    return "+".join(terms)

def _implicit_case(unit,src:Sources):
    pr,pr_s=src.load("non-neural-program-search","scientia_x.implicit_geometry")
    own,own_s=src.load("non-neural-program-search","scientia_x.implicit_geometry_verify")
    ap,ap_s=src.load("science","apedp_dyn.equation_compression_checker")
    scalar,sc_s=src.load("science","apedp_dyn.independent_equation_audit")
    c0=3
    c1=4 if unit==84 else 3
    def row(x,c):return [x,x*x+2*x+c]
    training=[row(x,c0)for x in range(-8,8)]
    held=_heldout(unit)
    cert=pr.discover(training,degree=2,max_scope=2)
    result=own.verify(cert,training,**held)
    exprs=[_poly_text(x)for x in cert["generators"]]
    target=f"x0*x0+2*x0+{c1}-x1"
    exact=[ap.equivalent(e,target,2) or ap.equivalent(e,f"-({target})",2) for e in exprs]
    # APEDP closed grammar evaluator is independent of SCIENTIA's polynomial evaluator.
    scalar_pass=[all(scalar.Expression(e,2)(tuple(r))==0.0 for rows in held.values()for r in rows)for e in exprs]
    cks=[_check("scientia_training_completeness",result["observed_chart_space_complete"],{"charts":result["certified_charts"],"relations":result["relations"]}),
         _check("scientia_disjoint_holdout",result["admitted"]==1,{"admitted":result["admitted"],"statuses":result["relations_status"]}),
         _check("apedp_exact_law_equivalence",len(exact)==1 and all(exact),{"equivalence":exact}),
         _check("apedp_scalar_holdout",len(scalar_pass)==1 and all(scalar_pass),{"passes":scalar_pass,"panel_commitment":_digest(held)})]
    return _finish(unit,"Implicit quadratic law "+("shifted heldout rejection" if unit==84 else "independently proven and heldout checked"),
                   pr_s,ap_s,[own_s,sc_s],{"training":training,"degree":2,"scope":2,"holdout_commitment":_digest(held)},
                   {"scientia_proposal":cert,"expressions":exprs},cks,"fail" if unit==84 else "pass",units={"x0":DIMLESS,"x1":DIMLESS})

def run_case(unit_id:int,repos:dict)->dict:
    if type(unit_id)is not int or not 69<=unit_id<=84:
        raise ValueError("track E supports units 69–84")
    src=Sources(repos)
    if unit_id<=72:return _field_case(unit_id,src)
    if unit_id<=75:return _repair_case(unit_id,src)
    if unit_id<=78:return _completion_case(unit_id,src)
    if unit_id<=82:return _rank_case(unit_id,src)
    return _implicit_case(unit_id,src)

if __name__=="__main__":
    repos={slug:str(ROOT/"repositories"/slug)for slug in PINS}
    out=[run_case(i,repos)for i in range(69,85)]
    print(json.dumps(out,indent=2,allow_nan=False))
    if not all(x["passed"]for x in out):
        raise SystemExit(1)
