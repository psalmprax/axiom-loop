"""Proof-gated QDC and QEC adapters for the exact hybrid engine."""
from fractions import Fraction
import numpy as np
from .hybrid import compile_hybrid

def compile_boolean(spec,**options):
    from axiom_loop.research.omega_qdc import compile_problem
    from apedp_dyn.omega_qdc_certificate import verify_receipt
    r=compile_problem(spec,**options)
    if r.get("status")!="CERTIFIED":raise ValueError("no certified compiler candidate")
    proof=verify_receipt(r)
    c=r["selected"]
    if spec["mode"]!="xor" or r["topology"] is not None:
        raise ValueError("hybrid Boolean adapter accepts unrouted XOR contracts only")
    if c["width"]>64:raise ValueError("hybrid template width")
    return r,proof

def verify_boolean_execution(receipt):
    from apedp_dyn.omega_qdc_certificate import verify_receipt
    from axiom_gtc.exact_frame_simulator import CONE,CZERO
    verify_receipt(receipt)
    p=receipt["problem"];c=receipt["selected"]
    if p["mode"]!="xor" or c["width"]>8 or receipt["topology"] is not None:raise ValueError("verification budget")
    n=p["inputs"];tables=p["tables"];count=n+len(tables)
    cases=0
    for word in range(1<<count):
        gates=[("X",q) for q in range(count) if word>>q&1]+list(c["gates"])
        plan=compile_hybrid(c["width"],gates)
        mass,den=plan.exact_probabilities()
        x=word&((1<<n)-1);want=word
        for j,t in enumerate(tables):want^=((t>>x)&1)<<(n+j)
        if mass[want]!=den or any(v!=CZERO for i,v in enumerate(mass) if i!=want):
            raise ArithmeticError("compiler execution discrepancy")
        cases+=1
    # Superposition over inputs, zero targets. Full probability certificate
    # plus independent QDC proof of phase and scratch restoration.
    plan=compile_hybrid(c["width"],[("H",q) for q in range(n)]+list(c["gates"]))
    mass,den=plan.exact_probabilities()
    want={x|sum(((t>>x)&1)<<(n+j) for j,t in enumerate(tables)) for x in range(1<<n)}
    if any(v*(1<<n)!=den if i in want else v!=CZERO for i,v in enumerate(mass)):
        raise ArithmeticError("superposition output discrepancy")
    return dict(cases=cases,superposition_outcomes=len(want),selected=c["label"],resources=c["resources"],circuit_sha256=c["circuit_sha256"])

def repetition_trial(n=7,shots=100000,seed=20270101):
    """Terminal bit-flip memory model, exact physical error model and decoder.
    Not a full fault-tolerant logical gate or phase-error correction.
    """
    from axiom_gtc.qwp_signed_posterior import IncrementalWalsh
    from apedp_dyn.nexus_qwp_r14 import exact_signed
    if type(n) is not int or n not in (3,5,7,9) or type(shots) is not int or not 1<=shots<=1_000_000:raise ValueError("trial budget")
    gates=[("H",0),("T",0),("H",0)]+[("CX",0,i) for i in range(1,n)]
    plan=compile_hybrid(n,gates)
    rng=np.random.default_rng(seed)
    ideal=plan.sample(shots,rng)
    mask=np.uint64((1<<n)-1)
    if np.any((ideal!=0)&(ideal!=mask)):raise ArithmeticError("encoding relation")
    faults=np.zeros(shots,dtype=np.uint64);loc=[];p=Fraction(1,16)
    for i in range(n):
        faults|=(rng.integers(0,16,size=shots,dtype=np.uint8)==0).astype(np.uint64)<<np.uint64(i)
        sig=((1<<(i-1)) if i else 0)^((1<<i) if i<n-1 else 0)^((1<<(n-1)) if i==0 else 0)
        loc.append([(sig,p)])
    received=ideal^faults
    syndrome=(received^(received>>np.uint64(1)))&np.uint64((1<<(n-1))-1)
    decoder=IncrementalWalsh(n-1,loc)
    signed=decoder.transform(1);truth=exact_signed(loc,n-1)
    if np.max(abs(signed-np.array([float(v) for v in truth])))>1e-12:raise ArithmeticError("decoder mass discrepancy")
    dec=(signed<0).astype(np.uint64)
    expected=np.array([v<0 for v in truth],dtype=np.uint64)
    if np.any((dec!=expected)&(abs(signed)>1e-12)):raise ArithmeticError("decoder decision discrepancy")
    source=ideal&1;raw=received&1;corrected=raw^dec[syndrome]
    exact_risk=(1-sum(abs(v) for v in truth))/2
    return dict(scope="terminal independent X-error repetition memory",qubits=n,shots=shots,
        raw_errors=int(np.count_nonzero(raw!=source)),decoded_errors=int(np.count_nonzero(corrected!=source)),
        exact_model_risk=str(exact_risk),exact_model_risk_float=float(exact_risk),verified_syndrome_states=len(signed),
        exact_signed_mass_error=float(np.max(abs(signed-np.array([float(v) for v in truth])))))
