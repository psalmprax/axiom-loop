"""Dependent actual bivariate STEM to guarded rational-domain handoff."""
from __future__ import annotations
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import json
from . import semantic as sx, semantic_r3 as r3, semantic_r4 as r4
from .contract import validate_receipt,canonical_bytes,content_id,rational
from .orchestrator import file_sha,source_record

def poly(terms,names,unit=sx.ZERO_UNIT):
    out=sx._const(0,unit)
    for ex,coef in terms:
        if not Fraction(coef):continue
        term=sx._const(Fraction(coef),unit)
        for name,p in zip(names,ex,strict=True):
            if p: term=sx._bin("mul",term,sx._pow(sx._var(name),p))
        out=sx._bin("add",out,term)
    return out

def expression(n,d,h,names,unit):
    frac=sx._bin("div",poly(n,names,unit),poly(d,names))
    if h is not None:
        p=poly(h,names)
        frac=sx._bin("mul",frac,sx._bin("div",p,p))
    return frac

def check_rows(repos,full):
    sources=full["sources"]
    sci=sx._repo(repos,"non-neural-program-search")
    verifier=sx._scientia(sci)
    source=sx._source(sci,"non-neural-program-search","src/scientia_x/verification.py")
    source2=next(x for x in sources if x.get("repository")=="psalmprax/axiom-gtc")
    counts={k:0 for k in ("admitted","linked_receipts","truth_equivalent","verified_forms",
                          "r3_positive_factor_equivalent","r4_positive_factor_equivalent",
                          "new_hole_refused","wrong_units_refused","refused_retained")}
    rows=[]
    for panel in ("development","independent_holdout"):
        for row in full[panel]["rows"]:
            actual=row["r4"]
            admitted=actual["admitted"]
            counts["admitted"]+=int(admitted)
            if not admitted:counts["refused_retained"]+=1
            if actual["canonical_form"] is None:continue
            rec=validate_receipt(row["receipt"],row["problem"],row["candidate"])
            if (rec["status"]=="pass")!=admitted:raise ValueError("measurement admission changed")
            for obj in (row["problem"],row["candidate"],row["receipt"]):
                for provenance in obj["provenance"]:source_record(provenance,repos)
            source_record(row["candidate"]["producer"],repos)
            source_record(row["receipt"]["verifier"],repos)
            n,d,h=actual["canonical_form"]
            linked=[[[e,rational(Fraction(v).numerator,Fraction(v).denominator)] for e,v in p]for p in (n,d,h)]
            if linked!=row["candidate"]["result"]["canonical_numerator_denominator_exclusion"]:
                raise ValueError("detached expression does not match linked candidate")
            counts["linked_receipts"]+=1
            tn,td=row["truth_after_proposal"]
            if row["dimension"] not in ("length","mass"):raise ValueError("unrecognized measurement dimension")
            unit=(1,0,0,0,0,0,0)if row["dimension"]=="length" else (0,1,0,0,0,0,0)
            if row["problem"]["inputs"]["normalized_output_unit"]!=("mm" if row["dimension"]=="length" else "g"):
                raise ValueError("wrong physical output symbol")
            if row["problem"]["units"]["output"]!=list(unit):
                raise ValueError("detached dimension does not match linked problem")
            a=sx._poly_problem([("x","a"),("y","b")],expression(n,d,h,("x","y"),unit),source2,output_unit=unit)
            b=sx._poly_problem([("u","a"),("v","b")],expression(tn,td,None,("u","v"),unit),source,output_unit=unit)
            positive=deepcopy(a)
            p=poly([([0,0],"1"),([2,0],"1"),([0,2],"1")],("x","y"))
            original=positive["inputs"]["expression"]
            positive["inputs"]["expression"]=sx._bin("mul",original,sx._bin("div",p,p))
            hole=deepcopy(a)
            # Choose a rational point not excluded by the existing denominator.
            # A hole (x-r)^2+(y-s)^2 vanishes only at the selected point over Q.
            for x in (1,2):
                for y in (1,2):
                    if r4._literal(a,{"a":Fraction(x),"b":Fraction(y)}) is not None:break
                else:continue
                break
            else:raise ValueError("could not select explicit valid point for hole control")
            p=sx._bin("add",sx._pow(sx._bin("sub",sx._var("x"),sx._const(x)),2),
                     sx._pow(sx._bin("sub",sx._var("y"),sx._const(y)),2))
            hole["inputs"]["expression"]=sx._bin("mul",hole["inputs"]["expression"],sx._bin("div",p,p))
            other=(0,1,0,0,0,0,0)if row["dimension"]=="length" else (1,0,0,0,0,0,0)
            units=sx._poly_problem([("x","a"),("y","b")],expression(n,d,h,("x","y"),other),source2,output_unit=other)
            coords={"a":Fraction(x),"b":Fraction(y)}
            bounds=row["problem"]["inputs"]["declared_domain"]
            for val,interval in zip((x,y),bounds,strict=True):
                lo,hi=map(sx._fraction,interval)
                if not lo<=val<=hi:raise ValueError("hole point outside declared measurement domain")
            if r4._literal(a,coords) is None or r4._literal(hole,coords) is not None:
                raise ValueError("hole control is not a valid difference witness")
            decisions={"truth":r4.compare(a,b),"positive_r3":r3.compare(a,positive),
                       "positive_r4":r4.compare(a,positive),"hole":r4.compare(a,hole),"units":r4.compare(a,units)}
            for obj in (a,b,positive,hole):
                cert=r4.certify(obj)
                if not r4.verify_certificate(obj,cert,scientia_checker=verifier):
                    raise ValueError("independent SCIENTIA rational replay failed")
                counts["verified_forms"]+=1
            counts["truth_equivalent"]+=int(admitted and decisions["truth"]["status"]=="EXACT_EQUIVALENT")
            for name in ("positive_r3","positive_r4"):
                counts["r3_positive_factor_equivalent" if name.endswith("r3") else "r4_positive_factor_equivalent"]+=int(decisions[name]["status"]=="EXACT_EQUIVALENT")
            counts["new_hole_refused"]+=int(decisions["hole"]["status"]=="NOT_EQUIVALENT_IN_CONTRACT")
            counts["wrong_units_refused"]+=int(decisions["units"]["status"]=="NOT_EQUIVALENT_IN_CONTRACT")
            rows.append({"panel":panel,"name":row["name"],"regime":row["regime"],
                         "measurement_admitted":admitted,"decisions":decisions,
                         "measurement_problem_id":content_id(row["problem"]),
                         "measurement_candidate_id":content_id(row["candidate"]),
                         "measurement_receipt_id":content_id(row["receipt"]),
                         "measurement_domain":row["problem"]["inputs"]["declared_domain"],
                         "measurement_units":row["problem"]["units"],
                         "measurement_assumptions":row["problem"]["assumptions"],
                         "measurement_provenance":row["receipt"]["provenance"],
                         "math_scope":"global rational expression check, never expands measurement domain",
                         "explicit_hole_point":{"a":rational(x),"b":rational(y)}})
    return {"counts":counts,"rows":rows,"sources":sources+[source]}

def run_study(repos):
    out=Path(repos["r4_results_dir"])
    parents={i:json.loads((out/f"study-{i}.json").read_bytes())for i in (401,406)}
    if not all(x["result"]["passed"] for x in parents.values()):raise ValueError("unaccepted dependency")
    result=parents[406]["result"]
    artifact=out/"study-artifacts/stem_r4"/result["artifact"]
    if file_sha(artifact)!=result["artifact_sha256"]:raise ValueError("STEM evidence commitment mismatch")
    summary=check_rows(repos,json.loads(artifact.read_bytes()))
    counts=summary["counts"];n=len(summary["rows"])
    passed=(counts["truth_equivalent"]==counts["admitted"] and counts["linked_receipts"]==n
            and counts["r4_positive_factor_equivalent"]==n and counts["new_hole_refused"]==n
            and counts["wrong_units_refused"]==n and counts["verified_forms"]==4*n)
    return {**summary,"passed":passed,"scope":"Dependent actual synthetic bivariate STEM candidate receipts transferred into exact Q domain semantics; measurement evidence retained without promotion.",
            "parent_evidence_ids":sorted(x["evidence_id"]for x in parents.values()),
            "artifact_sha256":result["artifact_sha256"],
            "sources":summary["sources"]+[{"path":"axiom_loop/nexus/transfer_r4.py","sha256":file_sha(Path(__file__))}]}
