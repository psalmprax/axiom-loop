"""Versioned, fail-closed admission of matched local DQI score components.

R9 simulator-core receipts are readable evidence, not interchangeable with
legacy full-budget score-component receipts or a completed official CLI.
"""
import hashlib
import math
import re
from collections.abc import Mapping

SCHEMA = "axiom.dqi.receipt/v1"
FULL_SHOTS = 102400
_HASH = re.compile(r"[0-9a-f]{64}")

def _integer(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError("invalid integer")
    return value

def _hash(value):
    if not isinstance(value, str) or not _HASH.fullmatch(value):
        raise ValueError("invalid SHA-256")
    return value

def normalize_receipt(receipt):
    """Validate both historical wire formats without changing frozen evidence."""
    if not isinstance(receipt, Mapping) or receipt.get("schema", SCHEMA) != SCHEMA:
        raise ValueError("unsupported receipt schema")
    legacy = "identity" in receipt
    expected_scope = "score_components" if legacy else "simulator_core"
    if receipt.get("scope_version", expected_scope) != expected_scope:
        raise ValueError("receipt scope mismatch")
    if legacy and "candidate_sha256" in receipt:
        raise ValueError("ambiguous receipt identity")
    i = receipt["identity"] if legacy else receipt
    if not isinstance(i, Mapping):
        raise ValueError("invalid identity")
    circuit = _hash(i["circuit_sha256" if legacy else "candidate_sha256"])
    salt = i["salt"]
    if not isinstance(salt, str):
        raise ValueError("invalid salt")
    seed = i.get("seed") if legacy else None
    if seed is None:
        seed = int(hashlib.sha256((circuit+salt).encode()).hexdigest() if salt else circuit, 16)
    else:
        _integer(seed)
    shots = _integer(i["num_shots" if legacy else "shots"], 1)
    batch = _integer(i["batch_size" if legacy else "batch"], 1)
    verified = _integer(receipt["verified_shots"])
    if verified > shots or batch > shots:
        raise ValueError("invalid shot budget")
    status = receipt["status"]
    allowed = ("PASS_OFFICIAL_SCORE_COMPONENTS", "FAIL_OFFICIAL_ERROR_BOUND") if legacy else ("PASS_OFFICIAL_CORE", "FAIL_OFFICIAL_CORE")
    if status not in allowed:
        raise ValueError("invalid status for receipt format")
    score = receipt["score"]
    if score is not None and (type(score) not in (int,float) or not math.isfinite(score) or score <= 0):
        raise ValueError("invalid score")
    if status.startswith("PASS") and (score is None or verified != shots):
        raise ValueError("incomplete passing receipt")
    value = _integer(receipt["value_errors"])
    phase = _integer(receipt["phase_errors"])
    if value + phase > verified:
        raise ValueError("invalid error counts")
    epsilon = receipt["effective_error_rate"]
    if type(epsilon) not in (int,float) or not math.isfinite(epsilon) or not 0 <= epsilon <= 1:
        raise ValueError("invalid error bound")
    if status.startswith("PASS") and epsilon >= 1/16:
        raise ValueError("passing receipt exceeds error bound")
    if not legacy and (i["log2_delta"] != -128 or receipt.get("official_cli_completed") is not False):
        raise ValueError("invalid core-only scope")
    return {"schema":SCHEMA,"scope":expected_scope,
            "circuit":circuit,"salt":salt,"seed":seed,"verifier":_hash(i["verifier_sha256"]),
            "kickmix":_hash(i["kickmix_sha256"]),"batch":batch,"shots":shots,"verified":verified,
            "width":_integer(receipt["num_qubits" if legacy else "qubits"],1),
            "status":status,"score":score}

def effective_seed(r):
    return normalize_receipt(r)["seed"]

def admission(assembly,candidate,baseline,*,require_width=889):
    errors=[];pairs=[]
    try:
        _integer(require_width,1)
        if not isinstance(assembly, Mapping):
            raise ValueError("invalid assembly")
        width=_integer(assembly["width"],1)
        source=_hash(assembly["source_hash"]); target=_hash(assembly["candidate_hash"])
        if source == target:
            raise ValueError("candidate equals source")
        if (assembly.get("all_sections_verified") is not True or assembly.get("all_registers_preserved") is not True
                or not isinstance(assembly.get("entry_audit"),str) or not assembly["entry_audit"].startswith("PASS ")):
            errors.append("whole-file source/interface verification missing")
        if width>require_width:errors.append("whole physical width above target")
        c=[normalize_receipt(x) for x in candidate]; b=[normalize_receipt(x) for x in baseline]
        if len(c)<2 or len({x["seed"] for x in c})!=len(c):
            errors.append("two independent candidate seeds required")
        if any(x["circuit"]!=target or x["width"]!=width for x in c):
            errors.append("candidate identity mismatch")
        def eligible(x):
            return x["scope"]=="score_components" and x["status"]=="PASS_OFFICIAL_SCORE_COMPONENTS" and x["shots"]==x["verified"]==FULL_SHOTS
        if not all(map(eligible,c)):
            errors.append("full official shot-budget score components missing; core-only evidence is diagnostic")
        for x in c:
            matching=[y for y in b if y["circuit"]==source and all(x[k]==y[k] for k in ("seed","verifier","kickmix","batch","shots","verified","scope"))]
            if (len(matching)!=1 or not eligible(x) or not eligible(matching[0])):continue
            y=matching[0]
            pairs.append({"candidate_salt":x["salt"],"candidate_score":x["score"],"baseline_score":y["score"],"strictly_better":x["score"]<y["score"]})
        if len(pairs)!=len(c) or any(not p["strictly_better"] for p in pairs):
            errors.append("strict matched-score improvement not established on every candidate seed")
    except (KeyError,TypeError,ValueError,OverflowError) as exc:
        errors.append("invalid evidence: "+str(exc))
    return {"promote_as_local_candidate":not errors,"leaderboard_record_verified":False,"reasons":errors,"paired_comparisons":pairs}
