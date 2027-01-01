"""Exact scope-aware NEXUS-QOS QEC admission policy."""
from fractions import Fraction
from pathlib import Path
import json
from campaign import D,c

SAME="phenomenological_memory_exact"
IDEAL="ideal_syndrome_independent_data_only"
FIXED="fixed_duration_destructive_memory"
CIRCUIT="circuit_level_empirical"
FINITE="finite_decoder_local_control"
CODE="code_geometry_only"
POLICY="nexus-qos-qec.admit.v1"

class Refusal(ValueError):pass
def frac(v):
    if type(v)is int:return Fraction(v)
    if type(v)is str:return Fraction(v)
    if type(v)is dict and set(v)=={"type","numerator","denominator"}and v["type"]=="rational"and type(v["numerator"])is int and type(v["denominator"])is int:
        x=Fraction(v["numerator"],v["denominator"])
        if x.numerator!=v["numerator"]or x.denominator!=v["denominator"]:raise Refusal("noncanonical rational")
        return x
    raise Refusal("error probability must be exact rational; no float or percent coercion")
def nat(x):return type(x)is int and x>0
def baseline(width):
    p=json.loads((D/"campaign.json").read_text())["problem"]
    try:b=p["inputs"]["baseline"][str(width)]
    except KeyError:raise Refusal("unsupported width")
    return {"width":width,"joint_upper":frac(b["joint_memory_upper"]),"physical":b["modeled_data_and_syndrome_qubits"],"distance":b["distance"]}
def decision(candidate):
    """No promotion without exact same model, independently verified proof, strict Pareto."""
    if type(candidate)is not dict or set(candidate)!={"scope","width","physical","joint_upper","proof_verified","same_contract","label","evidence_sha256"}:raise Refusal("invalid candidate envelope")
    scope=candidate["scope"];width=candidate["width"];physical=candidate["physical"];error=candidate["joint_upper"]
    if scope not in (SAME,FIXED,IDEAL,CIRCUIT,FINITE,CODE):raise Refusal("unknown noise/model scope")
    if type(candidate["proof_verified"])is not bool or type(candidate["same_contract"])is not bool:raise Refusal("nonboolean proof status")
    if not nat(width) or not nat(physical):raise Refusal("nonpositive width/footprint")
    if error is not None:
        e=frac(error)
        if not 0<=e<=1:raise Refusal("probability out of range")
    else:e=None
    h=candidate["evidence_sha256"]
    if type(h)is not str or len(h)!=64 or any(x not in "0123456789abcdef"for x in h):raise Refusal("unbound proof artifact")
    if scope==FIXED:
        if candidate["same_contract"]:raise Refusal("different extraction architecture cannot claim identical old code-distance contract")
        if not candidate["proof_verified"]or e is None:return {"decision":"refused","reason":"fixed-duration exact proof not established"}
        if width!=10000000 or e>Fraction(1,2000):return {"decision":"separate_research","reason":"fixed-duration target not established"}
        b=baseline(width)
        if e<=b["joint_upper"]and physical<=b["physical"]and (e<b["joint_upper"]or physical<b["physical"]):return {"decision":"fixed_duration_pareto_candidate","reason":"strict Pareto against original equal-duration terminal-memory benchmark; not active live-state correction","previous_joint_upper":str(b["joint_upper"]),"new_joint_upper":str(e),"previous_physical":b["physical"],"new_physical":physical}
        return {"decision":"separate_research","reason":"fixed-duration tradeoff or no strict win"}
    if scope!=SAME:
        if candidate["same_contract"]:raise Refusal("nonidentical scope cannot assert same contract")
        return {"decision":"separate_research","reason":"not the same exact phenomenological memory contract","scope":scope}
    if not candidate["same_contract"]or not candidate["proof_verified"]or e is None:return {"decision":"refused","reason":"same contract or independent exact bound not established"}
    b=baseline(width)
    if e>Fraction(1,2000):return {"decision":"refused","reason":"joint error target not established"}
    if e>b["joint_upper"]or physical>b["physical"]:return {"decision":"retained_incumbent","reason":"resource or error bound would regress"}
    if e==b["joint_upper"]and physical==b["physical"]:return {"decision":"retained_incumbent","reason":"no strict improvement"}
    return {"decision":"promoted_scoped_memory","reason":"strict exact same-model Pareto improvement","previous_joint_upper":str(b["joint_upper"]),"new_joint_upper":str(e),"previous_physical":b["physical"],"new_physical":physical}
