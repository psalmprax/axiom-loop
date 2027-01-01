"""Exact structured terminal observables on disconnected clean-state components.

A symbolic product across independently prepared copies is not an entangled
large state, a sampled experiment, or a hardware performance claim. Each local
V4 result is independently matched against a pinned APEDP dense-ring oracle.
"""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import hashlib
import importlib
import importlib.util
import json
from axiom_loop.nexusq.language import Program, ARITY, canonical
from axiom_loop.nexusq.runtime import _plan, _apedp_gates

OPERATION="simulation.structured_terminal"
GTC_PIN=("axiom_gtc.exact_frame_simulator","601ca605bd3e220adea196eb5864751a9ddfd06a3251f747b0981784c337cb6a","48bdba63f2eef0767a376922ddfc889f42065448")
APEDP_PIN=("apedp_dyn.nexus_qwp_r14","c757d4db2963b5e5a75ba5609b4f4b9482765060a064e4f4430861dcebf57bef","592f0d201cd85c4242fdec9afab0e28d6fcc46de")
LOOP_PINS={"axiom_loop/vqc/hybrid.py":"0ff2920efd88727ca7a82038f2750831e765ef445b6c66f6a32593cdf0f0dfdd","axiom_loop/nexusq/runtime.py":"721eddf862d11ad60cfbdf042a42c88930f4628c49efe3d08e13cbe02a152860"}

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()

def _pinned(spec):
    name,expected,commit=spec;where=importlib.util.find_spec(name)
    if where is None or not where.origin or sha(where.origin)!=expected:raise ValueError(f"required exact companion source not available: {name}")
    mod=importlib.import_module(name)
    if sha(mod.__file__)!=expected or Path(mod.__file__).resolve()!=Path(where.origin).resolve():raise ValueError(f"companion source changed on load: {name}")
    return mod,{"source_sha256":expected,"source_commit":commit}

def _sources():
    root=Path(__file__).resolve().parents[3]
    for path,expected in LOOP_PINS.items():
        if sha(root/path)!=expected:raise ValueError(f"required LOOP source changed: {path}")
    gtc,gpin=_pinned(GTC_PIN);apedp,apin=_pinned(APEDP_PIN)
    return gtc,apedp,{"AXIOM-GTC":gpin,"APEDP":apin,"AXIOM-LOOP":{"source_sha256_by_path":LOOP_PINS,"base_commit":"cd381da3a3217479f9d242c7313ca282c29f1b4d"}}

def _request(params):
    if type(params) is not dict or set(params)!={"width","gates","preparations","event"}:raise ValueError("structured simulation parameter schema")
    width,gates,copies,event=(params[k] for k in ("width","gates","preparations","event"))
    if type(width) is not int or not 1<=width<=64 or type(gates) is not list or len(gates)>256 or type(copies) is not int or not 1<=copies<=1_000_000_000//width or event!="all_zero":raise ValueError("structured simulation domain/budget")
    if any(type(g) is not list for g in gates):raise ValueError("gate list required")
    program=Program("structured",width,tuple(tuple(g) for g in gates))
    return program,copies

def _partition(program):
    # Independent union-find with a final one-owner/all-gates partition check.
    parent=list(range(program.width))
    def root(q):
        while parent[q]!=q:parent[q]=parent[parent[q]];q=parent[q]
        return q
    for _,q,*rest in program.gates:
        for r in rest:parent[root(r)]=root(q)
    groups=defaultdict(list)
    for q in range(program.width):groups[root(q)].append(q)
    wires=sorted((tuple(v) for v in groups.values()),key=lambda x:x[0]);owner={q:i for i,ws in enumerate(wires) for q in ws}
    if len(owner)!=program.width or any(len(ws)>8 for ws in wires):raise ValueError("connected coherent component exceeds 8-wire exact oracle budget")
    local=[[] for _ in wires]
    for g in program.gates:
        idx=owner[g[1]]
        if any(owner[q]!=idx for q in g[1:]):raise ArithmeticError("cross-component gate")
        ws=wires[idx];local[idx].append((g[0],*(ws.index(q) for q in g[1:])))
    if sum(map(len,local))!=len(program.gates):raise ArithmeticError("gate partition incomplete")
    return [(ws,tuple(gs)) for ws,gs in zip(wires,local,strict=True)]

def _real(v):
    a,b,c,d=v.coeffs
    if c or b!=-d:raise ArithmeticError("probability not exactly real")
    return {"a":a,"b":b,"exp":v.exp}

def _local(gtc,apedp,width,gates):
    p=Program("component",width,gates)
    masses,denom=_plan(p,4096).exact_probabilities()
    reference=[gtc.Cyclo(c,e) for c,e in apedp.exact_basis_probabilities(width,_apedp_gates(gates))]
    if len(reference)!=1<<width or len(masses)!=len(reference) or any(m!=r*denom for m,r in zip(masses,reference,strict=True)) or sum(reference,gtc.CZERO)!=gtc.CONE or any(v.real_sign()<0 for v in reference):raise ArithmeticError("local independent exact probability mismatch")
    expectation=sum((v*i.bit_count() for i,v in enumerate(reference)),gtc.CZERO)
    return reference,expectation

def run(params):
    program,copies=_request(params);partition=_partition(program)
    gtc,apedp,pins=_sources();cache={};groups={};zero=gtc.CONE;ones=gtc.CZERO;reference_outcomes=0
    for ws,gs in partition:
        key=(len(ws),gs)
        if key not in cache:
            vals,exp=_local(gtc,apedp,*key);cache[key]=(vals,exp);groups[key]=[];reference_outcomes+=len(vals)
        vals,exp=cache[key];groups[key].append(list(ws));zero=zero*vals[0];ones=ones+exp
    # Direct full-width oracle only when affordable. Wide products instead use
    # the explicit exact structural no-cross-component-gate certificate.
    whole_dense=False
    if program.width<=8:
        vals=[gtc.Cyclo(c,e) for c,e in apedp.exact_basis_probabilities(program.width,_apedp_gates(program.gates))]
        if vals[0]!=zero or sum((v*i.bit_count() for i,v in enumerate(vals)),gtc.CZERO)!=ones:raise ArithmeticError("whole dense oracle disagrees with product")
        whole_dense=True
    factors=[]
    for key,ws_list in groups.items():
        vals,exp=cache[key]
        factors.append({"local_width":key[0],"local_gates":[list(g) for g in key[1]],"component_wires":ws_list,"multiplicity":len(ws_list),"zero_probability":_real(vals[0]),"power":len(ws_list)*copies,"local_probability_distribution":[_real(v) for v in vals]})
    exact={"width":program.width,"independent_preparations":copies,"addressed_wire_slots":program.width*copies,"zero_probability_per_preparation":_real(zero),"all_zero_event":{"type":"exact_symbolic_product","factors":[{"base":f["zero_probability"],"power":f["power"]} for f in factors]},"expected_ones_per_preparation":_real(ones),"expected_ones_all_preparations":_real(ones*copies),"components":factors}
    metrics={"component_count":len(partition),"distinct_component_evaluations":len(cache),"unshared_component_evaluations":len(partition),"exact_outcomes_independently_verified":reference_outcomes,"local_dense_cells_unshared":sum(1<<len(ws) for ws,_ in partition),"local_dense_cells_cached":sum(1<<w for w,_ in cache),"global_dense_state_size_analytic_only":str(1<<program.width),"materialized_global_state":False,"actual_preparations_sampled":0,"whole_dense_oracle_executed":whole_dense}
    proof={"method":"exact local V4/independent dense cyclotomic equality plus complete disjoint gate ownership","request_sha256":digest(params),"program_sha256":program.digest,"partition_sha256":digest([[list(ws),[list(g) for g in gs]] for ws,gs in partition]),"sources":pins,"all_local_probabilities_equal":True,"complete_gate_ownership":True,"whole_dense_oracle":whole_dense,"independent_preparations":True,"matched_cost_scope":"unshared vs cached identical component solves; excludes setup/verification runtime; no measured speed claim"}
    return {"schema":"nexus.scientific.result.v1","operation":OPERATION,"source_sha256":sha(__file__),"backend":"VQC exact local factorization + independent APEDP dense ring","scope":"clean-state terminal-Z independent components up to8 coherent wires each, width<=64, symbolic repeated independent product; no physical simulation or sampled shots","verified":True,"status":"promoted" if len(cache)<len(partition) else "retained","metrics":metrics,"exact_result":exact,"proof":proof}
