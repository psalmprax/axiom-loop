"""Dependent R2 handoff: law identity without evidence inheritance, and real
development-selected field dispatch on a second frozen confirmation panel.
"""
from __future__ import annotations
from fractions import Fraction
from pathlib import Path
import json
import random
from . import contract as c
from . import semantic as sem
from . import learning

def word_mul(a,b,p):
    z=0;n=p.bit_length()-1
    while b:
        if b&1:z^=a
        b>>=1;a<<=1
        if a>>n:a^=p
    return z

def _apply(cols,v):
    x=0
    for i,c0 in enumerate(cols):
        if v>>i&1:x^=c0
    return x

def fresh_panel():
    """New fixed seed, families distinct from the original named splits."""
    rng=random.Random(948172)
    rows=[]
    for i in range(48):
        n=12 if i%2==0 else 24;p={12:4179,24:16777243}[n]
        frames=[]
        for axis in range(3):
            cols=[1<<j for j in range(n)]
            for _ in range(8*n):
                a,b=rng.sample(range(n),2);cols[a]^=cols[b]
            frames.append(cols)
        L,R,O=frames
        if i<12:L=R[:]
        truth=[[_apply(O,word_mul(a,b,p))for b in R]for a in L]
        observed=[r[:]for r in truth]
        if i<12:
            family="confirmation_symmetric_single_triangle"
            for j in range(1,n):
                for k in range(j+1,n):
                    if rng.randrange(3)==0:observed[j][k]=None
        elif i<24:
            family="confirmation_rectangular_permuted"
            rr=rng.sample(range(n),n//2);cc=rng.sample(range(n),n//2)
            for j in rr:
                for k in cc:observed[j][k]=None
        elif i<36:
            family="confirmation_staggered_cross"
            columns=rng.sample(range(n),max(2,n//3))
            keep=i%n
            for j in range(n):
                if j==keep:continue
                observed[j][columns[j%len(columns)]]=None
                observed[j][columns[(j+1)%len(columns)]]=None
        elif i<42:
            family="confirmation_missing_diagonal"
            for j in range(n):observed[j][j]=None
        else:
            family="confirmation_corrupt_dense"
            j,k=rng.randrange(n),rng.randrange(n)
            observed[j][k]^=1
        rows.append({"id":i,"family":family,"degree":n,"observed":observed,"truth":truth})
    return {"schema":"nexus-r2-dispatch-confirmation/1","seed":948172,"cases":rows}

def _read_study(results_dir,unit):
    doc=json.loads((results_dir/f"study-{unit}.json").read_bytes())
    if not doc["result"]["passed"]:raise ValueError("unverified parent")
    return doc

def _law_problem(row,name,horner):
    num,den,excluded=row["portfolio_integrated"]["canonical_form"]
    if den!=["1"] or excluded!=["1"]:
        return None  # R2 semantic polynomial dispatcher cannot erase poles.
    unit=tuple(row["problem"]["units"]["y"])
    # Both mm and gram are 1/1000 of their coherent SI base units.
    coeff=[Fraction(q)/1000 for q in num]
    x=sem._var(name)
    if horner:
        expr=sem._const(coeff[-1],unit)
        for q in reversed(coeff[:-1]):expr=sem._bin("add",sem._bin("mul",expr,x),sem._const(q,unit))
    else:
        expr=sem._const(0,unit)
        for k,q in enumerate(coeff):
            t=sem._const(q,unit)
            if k:t=sem._bin("mul",t,sem._pow(x,k))
            expr=sem._bin("add",expr,t)
    return sem._poly_problem([(name,"declared_dimensionless_input")],expr,row["candidate"]["producer"],
        assumptions=["synthetic law expression only","coefficients exactly converted to coherent SI output units"],
        constraints=["declared x in [1/4,9/2]","law identity does not transfer calibration or holdout evidence"],
        objective="exact normalized law identity",output_unit=unit)

def run_study(repos):
    results_dir=Path(repos["r2_results_dir"])
    out=Path(repos["study_output"]);out.mkdir(parents=True,exist_ok=True)
    s=_read_study(results_dir,201);e=_read_study(results_dir,205);f=_read_study(results_dir,206)
    proof_rows=f["result"]["runs"];bylaw={}
    for row in proof_rows:bylaw.setdefault(row["law"],[]).append(row)
    comparisons=[]
    for law,rows in sorted(bylaw.items()):
        exact,noisy=sorted(rows,key=lambda a:a["regime"])
        a=_law_problem(exact,"x",False);b=_law_problem(noisy,"t",True)
        if a is None or b is None:
            comparisons.append({"law":law,"status":"UNSUPPORTED_RATIONAL_DOMAIN_RETAINED",
                 "parent_receipts":[c.content_id(x["receipt"])for x in (exact,noisy)]})
            continue
        result=sem.compare(a,b)
        comparisons.append({"law":law,"status":result["status"],"semantic_id":sem.semantic_id(a),
               "parent_receipts":[c.content_id(x["receipt"])for x in (exact,noisy)],
               "independent_evidence_status":[exact["receipt"]["status"],noisy["receipt"]["status"]],
               "evidence_inherited":False})
    # Frozen before checkpoint inference. No route receives truth or (re)trains.
    panel=fresh_panel()
    pane=c.canonical_bytes(panel)
    (out/"fresh-dispatch-panel.json").write_bytes(pane)
    fixture_id=c.content_id(panel)
    cp_path=results_dir/"study-artifacts"/"learning"/"checkpoint.json"
    cp=learning.load_checkpoint(cp_path,e["result"]["artifacts"]["checkpoint"])
    metrics={name:{"qualified":0,"wrong_certificates":0,"refused":0,"attempts":0,"calls":0,"negative_qualifications":0}for name in
             ("fixed_split_portfolio","heuristic","learned_seed11")}
    records=[]
    for item in panel["cases"]:
        row={"id":item["id"],"family":item["family"],"observed_id":c.content_id(item["observed"]),"policies":{}}
        for name,val in metrics.items():
            r=learning.dispatch_observed(item["observed"],cp,repos,policy=name)
            qualified=r["status"]=="certified"and r["verification"]["tensor"]==item["truth"]
            wrong=r["status"]=="certified" and not qualified
            val["qualified"]+=int(qualified);val["wrong_certificates"]+=int(wrong)
            val["refused"]+=int(r["status"]=="refused")
            val["attempts"]+=r["attempts"];val["calls"]+=r["calls"]
            val["negative_qualifications"]+=int(qualified and item["id"]>=36)
            if not 0<=r["attempts"]<=8 or not 1<=r["calls"]<=2:raise ValueError("confirmation budget")
            row["policies"][name]={"qualified":qualified,"wrong_certificate":wrong,"status":r["status"],
                                   "attempts":r["attempts"],"calls":r["calls"],"receipt_id":c.content_id(r)}
        records.append(row)
    # No comparison result can auto-admit a previously refused scientific claim.
    poles=sum(x["status"]=="UNSUPPORTED_RATIONAL_DOMAIN_RETAINED" for x in comparisons)
    equivalent=sum(x["status"]=="EXACT_EQUIVALENT" for x in comparisons)
    cubic=next(x for x in comparisons if x["law"]=="cubic")
    valid=equivalent==3 and poles==5 and cubic["independent_evidence_status"]==["pass","fail"] and not cubic["evidence_inherited"]
    no_wrong=all(not v["wrong_certificates"] for v in metrics.values())
    (out/"fresh-dispatch-results.json").write_bytes(c.canonical_bytes(records))
    return {"passed":valid and no_wrong,"scope":"actual R2 dependent law identities and fresh inference using a frozen verified-development bundle; no model refit, no evidence inheritance, no automatic promotion",
            "sources":e["result"]["sources"]+f["result"]["sources"],"parent_evidence_ids":[s["evidence_id"],e["evidence_id"],f["evidence_id"]],
            "law_comparisons":comparisons,"exact_law_duplicate_pairs":equivalent,"rational_declined_pairs":poles,
            "refused_noisy_cubic_not_promoted":valid,"confirmation_fixture_id":fixture_id,
            "checkpoint_sha256":e["result"]["artifacts"]["checkpoint"],"confirmation_cases":48,
            "metrics":metrics,"records":records,"weights_changed":False,"auto_promoted":False}
