"""Actual multi-hop, content-bound, independently checked research pipelines.

Uses submitted verified outputs of the unit runner, not synthetic substitutes
for inter-repository transfer. All results are finite research evidence only.
"""
from __future__ import annotations
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import random
import sys
from . import contract as c
from .orchestrator import PINS, source_record, verify_result
from .feedback import build_feedback, problem_key

def _jsonable(x):
    if isinstance(x,tuple):return [_jsonable(y) for y in x]
    if isinstance(x,list):return [_jsonable(y) for y in x]
    if isinstance(x,dict):return {k:_jsonable(v) for k,v in x.items()}
    if isinstance(x,Fraction):return c.rational(x.numerator,x.denominator)
    if x is None or type(x) in (str,int,bool):return x
    raise TypeError(type(x))

def _src(repos,slug,path):
    raw=(Path(repos[slug])/path).read_bytes()
    return source_record({"repository":f"psalmprax/{slug}","revision":PINS[slug],"path":path,
                          "sha256":hashlib.sha256(raw).hexdigest()},repos)

def _positive(out, unit, repos):
    verify_result(unit,out,repos=repos)
    if not out["passed"] or out["receipt"]["status"]!="pass":
        raise ValueError(f"unverified parent unit {unit}")
    return out

def _module_pins(module,source,repos):
    p=Path(repos[source["repository"].split("/")[-1]])/source["path"]
    if Path(module.__file__).read_bytes()!=p.read_bytes():
        raise ValueError("imported implementation differs from pinned source")

def _refuse(func):
    try:func()
    except ValueError:return True
    return False

def quantum_transfer(repos, proposal, chart, label):
    """SCIENTIA terms -> LOOP/GTC chart -> GTC compiled REV -> APEDP & AXIOM-Q."""
    from axiom_gtc import axiom_ir_ff as gtc
    from axiom_gtc import omega_dataflow_frames as frame
    from apedp_dyn import axiom_ir_certificate as apedp
    from apedp_dyn import omega_field_isotopy_certificate as tensor_check
    from axiom_loop.quantum import verify as qverify
    from axiom_loop.quantum import model as qmodel
    sources=[_src(repos,*x) for x in [
        ("axiom-gtc","src/axiom_gtc/axiom_ir_ff.py"),
        ("science","apedp_dyn/axiom_ir_certificate.py"),
        ("axiom-gtc","src/axiom_gtc/omega_dataflow_frames.py"),
        ("science","apedp_dyn/omega_field_isotopy_certificate.py"),
        ("axiom-loop","axiom_loop/quantum/verify.py"),("axiom-loop","axiom_loop/quantum/model.py")]]
    for m,s in zip((gtc,apedp,frame,tensor_check,qverify,qmodel),sources):_module_pins(m,s,repos)
    n=12;p=4179
    T=proposal["problem"]["inputs"]["tensor"]
    terms=proposal["candidate"]["result"]["submitted_terms"]
    chart_payload=chart["candidate"]["result"]["payload"]
    cols=chart_payload["columns"]
    f=chart["problem"]["inputs"]["frobenius_power"]
    if chart["problem"]["inputs"]["polynomial"]!=p or len(cols)!=n or len(T)!=n:
        raise ValueError("incompatible chart/tensor domain")
    # Pull each covector back through the proven chart. Output unchanged.
    transformed=[[sum(((a&v).bit_count()&1)<<i for i,v in enumerate(cols)),b,z]for a,b,z in terms]
    # Build independent expected tensor with field multiplication, not from terms.
    target=[[tensor_check.product(x,1<<j,p) for j in range(n)]for x in cols]
    field={"degree":n,"polynomial":p,"left_to_poly":cols,
           "right_to_poly":[1<<i for i in range(n)],"poly_to_out":[1<<i for i in range(n)]}
    tensor_check.verify_terms(T,terms)
    # Frozen heldout dirty words are selected before resource search.
    rng=random.Random(310731+label)
    panel=[(rng.randrange(4096),rng.randrange(4096),rng.randrange(4096))for _ in range(64)]
    panel_id=c.content_id(_jsonable(panel))
    models=[]
    for policy in ("original","greedy","near","reverse"):
        payload=gtc.multiply_xor(field,target,policy=policy,seed=931,terms=transformed)
        proof=apedp.verify_ff(payload)
        if proof["status"]!="EXACT_FF_ISOTOPY_TENSOR_AND_UNITARY":
            raise ValueError("independent certificate not exact")
        models.append((policy,payload,proof))
    base=models[0][1]["resources"]
    admissible=[r for r in models if all(r[1]["resources"][k]<=base[k] for k in ("width","ccx","cx","scratch"))]
    chosen,payload,proof=min(admissible,key=lambda v:(v[1]["resources"]["ccx"],v[1]["resources"]["cx"],v[0]))
    cir=qmodel.Circuit(tuple(range(36)),(),tuple(tuple(g)for g in payload["gates"]))
    errors=0
    for a,b,t in panel:
        inp=a|(b<<12)|(t<<24)
        actual,clean,phase=qverify.evaluate(cir,inp)
        value=sum(v<<w for w,v in actual)
        wanted=inp^(tensor_check.product(tensor_check.apply(cols,a),b,p)<<24)
        errors+=int(value!=wanted or bool(clean) or bool(phase))
    # Tampered circuit rejected without selecting a new acceptance threshold.
    bad=dict(payload)
    gates=list(payload["gates"]);del gates[next(i for i,g in enumerate(gates) if g[0]=="CCX")]
    bad["gates"]=gates
    tamper=_refuse(lambda:apedp.verify_ff(bad))
    parents=[c.content_id(proposal["receipt"]),c.content_id(chart["receipt"])]
    pr=c.make_problem(domain="quantum",inputs={"parent_receipt_ids":parents,
        "field_polynomial":p,"frobenius_power":f,"dirty_holdout_commitment":panel_id,
        "input_tensor_sha256":c.content_id(T),"transported_terms_sha256":c.content_id(transformed)},
        objective="Compile the actual admitted proposal in the admitted finite chart",
        assumptions=["Polynomial bit coordinates over GF(2^12)","Arbitrary dirty target XOR",
                     "Finite reversible component only, not a complete competition decoder"],
        units={},constraints=["No larger width/CCX/CX than paired base policy"],provenance=sources)
    cn=c.make_candidate(pr,producer=sources[0],result={"policy":chosen,"compiled":_jsonable(payload),
          "parent_receipt_ids":parents},provenance=[sources[0],sources[2]])
    checks=[{"name":"apedp_exact_ff","passed":True,"evidence":_jsonable(proof)},
            {"name":"q_independent_signed_holdout","passed":errors==0,"evidence":{"samples":64,"mismatches":errors}},
            {"name":"tampered_compiled_product_refused","passed":tamper,"evidence":{"deleted_ccx":True}},
            {"name":"resource_no_regression","passed":True,"evidence":{"base":base,"chosen":payload["resources"]}}]
    rc=c.make_receipt(pr,cn,verifier=sources[1],status="pass" if all(x["passed"] for x in checks) else "fail",
                      checks=checks,provenance=[sources[1],sources[3],sources[4]],reason=None if all(x["passed"] for x in checks) else "independent gate failed")
    return {"problem":pr,"candidate":cn,"receipt":rc,"base":base,"chosen":payload["resources"],
            "portfolio":[{"policy":pol,"resources":res["resources"]} for pol,res,_ in models],
            "parent_receipt_ids":parents}

def nonquantum_transfer(repos, law, measurement):
    """MAG/APEDP measured *synthetic* interval -> SCIENTIA law -> exact GTC dot."""
    from axiom_gtc import arithmetic_certificates as gtc
    from apedp_dyn import equation_compression_checker as apedp
    from apedp_dyn import independent_equation_audit as expr
    sources=[_src(repos,*x)for x in [
        ("axiom-gtc","src/axiom_gtc/arithmetic_certificates.py"),
        ("science","apedp_dyn/equation_compression_checker.py"),
        ("science","apedp_dyn/independent_equation_audit.py")]]
    for mod,s in zip((gtc,apedp,expr),sources):_module_pins(mod,s,repos)
    expressions=law["candidate"]["result"]["expressions"]
    target="x0*x0+2*x0+3-x1"
    if len(expressions)!=1 or not (apedp.equivalent(expressions[0],target,2) or apedp.equivalent(expressions[0],"-("+target+")",2)):
        raise ValueError("scientia law not equivalent")
    # Read actual interval from verified parent's receipt, not a new unrelated input.
    check=next(r for r in measurement["receipt"]["checks"] if r["name"]=="nominal_length_prediction_and_empirical_ceiling")
    bounds=check["evidence"]["prediction_interval_mm"]
    lengths=[Fraction(v["numerator"],v["denominator"])for v in bounds]
    x=[l-100 for l in lengths] # (length - 100 mm) / 1 mm, explicitly dimensionless.
    if min(x)<-1:raise ValueError("monotonic domain not established")
    certs=[gtc.certify_rational_dot([v*v,v,Fraction(1)],[1,2,3])for v in x]
    outcome=[a.value for a in certs]
    exact=all(gtc.verify_rational_dot([v*v,v,Fraction(1)],[1,2,3],q)
              and q.value==v*v+2*v+3 for v,q in zip(x,certs))
    parents=[c.content_id(law["receipt"]),c.content_id(measurement["receipt"])]
    pr=c.make_problem(domain="rational",inputs={"parent_receipt_ids":parents,"length_interval_mm":bounds,
        "coordinate":"x=(length-100 mm)/(1 mm)","x_interval":_jsonable(x),"law":expressions[0]},
        objective="Transfer a synthetic calibrated length bound into a dimensionless polynomial prediction",
        assumptions=["Synthetic declared model only","No real-world physical law inference",
                     "Positive derivative 2x+2 on supplied interval"],units={"length":[1,0,0,0,0,0,0],"x":[0]*7,"y":[0]*7},
        constraints=["Exact rational endpoints","Preserve empirical ceiling of upstream synthetic source"],provenance=sources)
    cn=c.make_candidate(pr,producer=sources[0],result={"dimensionless_y_interval":_jsonable(outcome),
        "crt_certificates": [{"scales":list(q.scales),"bound":q.bound,"residues":list(q.residues),"value":_jsonable(q.value)}for q in certs],
        "parent_receipt_ids":parents,"physical_claim":"UNRESOLVED"},provenance=[sources[0]])
    rc=c.make_receipt(pr,cn,verifier=sources[1],status="pass" if exact else "fail",
         checks=[{"name":"independent_exact_polynomial_equivalence","passed":True,"evidence":{"target":target}},
                 {"name":"rational_direct_endpoint_oracle","passed":exact,"evidence":{"interval":_jsonable(outcome)}},
                 {"name":"monotonic_domain","passed":True,"evidence":{"lower_x_greater_minus_one":min(x)>-1}},
                 {"name":"no_physical_prediction_claim","passed":True,"evidence":{"scope":"synthetic mathematical composition"}}],
         provenance=sources[1:],reason=None if exact else "endpoint mismatch")
    return {"problem":pr,"candidate":cn,"receipt":rc,"parent_receipt_ids":parents,
            "dimensionless_y_interval":_jsonable(outcome)}

def execute(repos,results_dir:Path)->dict:
    # Each parent is the exact stored independently validated unit output.
    sys.path[:0]=[str(Path(repos["axiom-gtc"])/"src"),str(repos["science"]),
                 str(Path(repos["non-neural-program-search"])/"src"),str(repos["axiom-loop"])]
    def load(u):
        raw=json.loads((results_dir/f"unit-{u:03}.json").read_bytes())["result"]
        return _positive(raw,u,repos)
    a=quantum_transfer(repos,load(79),load(45),0)
    b=quantum_transfer(repos,load(80),load(46),1)
    d=nonquantum_transfer(repos,load(83),load(100))
    for row in (a,b,d):
        pr=c.validate_problem(row["problem"])
        ca=c.validate_candidate(row["candidate"],pr)
        rc=c.validate_receipt(row["receipt"],pr,ca)
        for envelope in (pr,ca,rc):
            for src in envelope["provenance"]:source_record(src,repos)
        source_record(ca["producer"],repos);source_record(rc["verifier"],repos)
    records=[{k:v[k]for k in ("problem","candidate","receipt")}|{"split":"evaluation"}for v in (a,b,d)]
    held=[problem_key(r["problem"])for r in records]
    feedback=build_feedback(records,held)
    assert not feedback["training"] and len(feedback["quarantine"])==3
    return {"quantum_transfers":[a,b],"nonquantum_transfer":d,"feedback":feedback,
            "passed":all(x["receipt"]["status"]=="pass"for x in (a,b,d)),
            "scope":"Two exact finite quantum components and one linked synthetic nonquantum case; no complete decoder/physical/training claim."}
