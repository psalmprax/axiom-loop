"""Dependent STEM → rational representation handoff; algebra is not measurement admission."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction
from copy import deepcopy
import json
from . import semantic as r2,semantic_r3 as s,stem_r3 as stem
from .contract import content_id,validate_receipt
from .orchestrator import file_sha,source_record

def poly(cs,name,unit=r2.ZERO_UNIT):
    out=r2._const(0,unit)
    for i,c in enumerate(cs):
        if not Fraction(c):continue
        term=r2._const(Fraction(c),unit)
        if i:term=r2._bin("mul",term,r2._pow(r2._var(name),i))
        out=r2._bin("add",out,term)
    return out

def expression(n,d,h,name,unit):
    frac=r2._bin("div",poly(n,name,unit),poly(d,name))
    if h is not None:
        p=poly(h,name)
        frac=r2._bin("mul",frac,r2._bin("div",p,p))
    return frac

def check_rows(repos,full):
    sources=full["sources"]
    scientia=r2._repo(repos,"non-neural-program-search")
    source=r2._source(scientia,"non-neural-program-search","src/scientia_x/verification.py")
    source2=next(x for x in sources if x.get("repository")=="psalmprax/axiom-gtc")
    laws={x.name:x for x in stem.LAWS}
    counts={"linked_receipts":0,"admitted":0,"exact_guarded":0,"refused_retained":0,"unresolved_or_different":0,
            "injected_hole_refused":0,"wrong_dimension_refused":0,"exact_form_checks":0}
    seen={}
    rows=[]
    for row in full["runs"]:
        law=laws[row["law"]]
        actual=row["r3"]
        admitted=actual["admitted"]
        counts["admitted"]+=int(admitted)
        if not admitted:counts["refused_retained"]+=1
        if actual["canonical_form"] is None:continue
        if all(x in row for x in ("problem","candidate","receipt")):
            rec=validate_receipt(row["receipt"],row["problem"],row["candidate"])
            if (rec["status"]=="pass")!=admitted:raise ValueError("measurement admission changed")
            for obj in (row["problem"],row["candidate"],row["receipt"]):
                for provenance in obj["provenance"]:source_record(provenance,repos)
            counts["linked_receipts"]+=1
        n,d,h=actual["canonical_form"]
        unit=(1,0,0,0,0,0,0)if row["dimension"]=="length" else (0,1,0,0,0,0,0)
        a=r2._poly_problem([("x","coordinate")],expression(n,d,h,"x",unit),source2,output_unit=unit)
        b=r2._poly_problem([("z","coordinate")],expression(law.num,law.den,None,"z",unit),source,output_unit=unit)
        decision=s.compare(a,b)
        f=s.semantic_form(a)
        if not s.verify_rational_form(a,f):raise ValueError("independent rational replay failed")
        if not s.verify_rational_form(b,s.semantic_form(b)):raise ValueError("independent reference rational replay failed")
        counts["exact_form_checks"]+=2
        eq=decision["status"]=="EXACT_EQUIVALENT"
        counts["exact_guarded"]+=int(eq and admitted)
        counts["unresolved_or_different"]+=int(not eq and admitted)
        # Inject a new excluded point within the disclosed synthetic domain.
        # Algebraic equality never suffices to admit an altered domain.
        p=r2._bin("sub",r2._var("x"),r2._const(1))
        bad=deepcopy(a)
        bad["inputs"]["expression"]=r2._bin("mul",bad["inputs"]["expression"],r2._bin("div",p,p))
        counts["injected_hole_refused"]+=int(s.compare(a,bad)["status"]!="EXACT_EQUIVALENT")
        bad=deepcopy(a);bad["inputs"]["output_unit"]=[0]*7
        counts["wrong_dimension_refused"]+=int(s.compare(a,bad)["status"]!="EXACT_EQUIVALENT")
        if eq:
            sid=decision["semantic_ids"][0]
            seen.setdefault(sid,[]).append({"law":law.name,"regime":row["regime"],"measurement_admitted":admitted})
        rows.append({"law":law.name,"regime":row["regime"],"measurement_admitted":admitted,"semantic_decision":decision})
    return {"counts":counts,"rows":rows,"semantic_groups":list(seen.values()),"sources":sources+[source]}

def run_study(repos):
    out=Path(repos["r3_results_dir"])
    parents={i:json.loads((out/f"study-{i}.json").read_bytes())for i in (301,306)}
    if not all(x["result"]["passed"] for x in parents.values()):raise ValueError("dependent parent not passed")
    stem_result=parents[306]["result"]
    artifact=out/"study-artifacts/stem_r3"/stem_result["artifact"]
    if file_sha(artifact)!=stem_result["artifact_sha256"]:raise ValueError("stem evidence commitment mismatch")
    full=json.loads(artifact.read_bytes())
    summary=check_rows(repos,full);c=summary["counts"]
    passed=(c["admitted"]==full["totals"]["r3"]["admitted"] and c["exact_guarded"]==c["admitted"] and c["linked_receipts"]==len(summary["rows"])
            and c["injected_hole_refused"]==len(summary["rows"]) and c["wrong_dimension_refused"]==len(summary["rows"]))
    return {**summary,"passed":passed,"scope":"Dependent actual synthetic STEM reconstructions transferred into exact unit/guard-aware R3 semantic verifier. Expression equality alone never promotes a measurement.",
            "parent_evidence_ids":sorted(x["evidence_id"]for x in parents.values()),"artifact_sha256":stem_result["artifact_sha256"],
            "sources":summary["sources"]+[{"path":"axiom_loop/nexus/transfer_r3.py","sha256":file_sha(Path(__file__))}]}
