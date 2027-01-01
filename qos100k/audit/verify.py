"""Fail-closed independent audit of supported QOS ideal terminal measurement.

A receipt/digest is not proof of execution. A passing receipt below requires
streamed packed observations from an actual execution (or deterministic
re-execution) and independent mathematical invariants on the exact workload.
No physical-noise or universal fidelity interpretation is permitted.
"""
from __future__ import annotations
import hashlib, json, math, inspect
from pathlib import Path
from decimal import Decimal
import numpy as np
from scipy.special import betaincinv
from scipy.stats import binomtest
from oracle import AuditError,require,gate_list,resource_metrics,clifford_expectation,dense_state,dense_expectation

VERSION="qos.audit.v1"
TARGET=Decimal("0.0005")
ONE_SIDED_ALPHA=Decimal("0.05")
MAX_SHOTS=1_000_000
PINNED_STABILIZER_SHA="322bd8fcc1f10c09b3856d8ce236b38074678275532d43bdf52d586bc736c79a"

def canonical(x):
    """JSON canonical bytes; reject nonfinite float and non-string object keys."""
    def walk(v):
        if type(v) is dict:
            require(all(type(k) is str for k in v),"nonstring object key")
            for z in v.values():walk(z)
        elif type(v) in (list,tuple):
            for z in v:walk(z)
        elif type(v) is float:require(math.isfinite(v),"nonfinite JSON")
        else:require(v is None or type(v) in (str,int,bool),"unsupported JSON type")
    walk(x)
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()

def sha(x):return hashlib.sha256(canonical(x)).hexdigest()

def exact_int(x,lo,hi,msg):
    require(type(x) is int and lo<=x<=hi,msg);return x

def cp_upper(failures,shots,alpha=0.05):
    """Exact one-sided Clopper-Pearson method (beta quantile), with
    a conservative nextafter on floating result; no normal approximation."""
    n=exact_int(shots,1,MAX_SHOTS,"invalid positive shot count")
    k=exact_int(failures,0,n,"bad failure count")
    require(type(alpha) in (float,int,Decimal) and math.isfinite(float(alpha)) and 0<float(alpha)<1,"invalid alpha")
    alpha=float(alpha)
    if k==n:return 1.0
    if k==0:u=-math.expm1(math.log(alpha)/n)
    else:u=float(betaincinv(k+1,n-k,1-alpha))
    require(math.isfinite(u) and k/n<=u<=1,"CP computation invalid")
    return min(1.0,math.nextafter(u,math.inf))

def exact_target_decision(k,n,family_size):
    """Integer comparison of binomial CDF at target p=1/2000 with
    alpha=1/(20*family_size). CP upper < p iff CDF(p)<alpha.
    If observed k/n >= p, strict target is impossible; otherwise k<=500
    under the admitted n<=1e6, so exact numerator accumulation is bounded."""
    exact_int(n,1,MAX_SHOTS,"invalid positive shot count")
    exact_int(k,0,n,"bad failure count")
    exact_int(family_size,1,1000,"bad predeclared family size")
    if k*2000>=n:return False
    term=1999**n
    total=term
    for i in range(1,k+1):
        term,rem=divmod(term*(n-i+1),i*1999)
        require(rem==0,"noninteger binomial recurrence")
        total+=term
    return (20*family_size)*total<2000**n

def cp_result(k,n,family_size=1):
    exact_int(family_size,1,1000,"bad predeclared family size")
    u=cp_upper(k,n,ONE_SIDED_ALPHA/family_size)
    decision=exact_target_decision(k,n,family_size)
    # Displayed beta quantile is numerical; the strict pass/fail decision is
    # independently calculated with exact integers at the requested target.
    return {"failures":k,"shots":n,"observed_error_fraction":format(k/n,".17g"),
            "cp_upper_fraction":format(u,".17g"),"familywise_confidence":"0.95",
            "predeclared_family_size":family_size,"target_fraction":str(TARGET),
            "strictly_below_target":decision,"threshold_exact_integer_decision":True}

def circuit_ir(c):
    require(type(c) is dict and set(c)=={"version","qubits","gates","measure"} and c["version"]=="qos.circuit.v1","invalid QOS IR")
    n=exact_int(c["qubits"],1,100_000,"invalid width")
    # Terminal-only audit deliberately refuses mid-circuit measurement/classical control.
    g=gate_list(c["gates"],n)
    m=c["measure"]
    require(type(m) in (tuple,list) and len(m)>0 and len(m)<=n and
            all(type(q) is int and 0<=q<n for q in m)and len(set(m))==len(m),"invalid terminal measurements")
    return n,g,list(m)

def ghz_structure(c,kind,width_required=100_000):
    """Validate actual tree GHZ preparation. Basis change H on every wire
    required for the X witness. No identity/allocation substitutions allowed."""
    n,g,m=circuit_ir(c)
    require(n==width_required and n>=2,"wrong witness width")
    require(m==list(range(n)),"all wires must be measured once in canonical order")
    require(kind in ("GHZ_Z","GHZ_X"),"unknown GHZ witness")
    require(len(g)==(n if kind=="GHZ_Z" else 2*n),"wrong exact circuit length")
    require(g[0][0]=="H","no coherent root preparation")
    reached={g[0][1]}
    for op,*qs in g[1:n]:
        require(op=="CX" and qs[0]in reached and qs[1]not in reached,"not a coherent spanning CX tree")
        reached.add(qs[1])
    require(len(reached)==n,"unreached qubits")
    if kind=="GHZ_X":
        require(all(op=="H"for op,*q in g[n:]) and {q[0]for op,*q in g[n:]}==set(range(n)),"invalid X-basis measurement")
    met=resource_metrics(n,g)
    require(met["touched_wires"]==n and met["largest_connected_component"]==n and met["interacted_wires"]==n,"allocation-only or disconnected circuit")
    require(met["static_toffoli_like"]==0 and met["static_t_rotations"]==0,"invalid expected Clifford resources")
    # Independent backward-Pauli certificates for the selected global parity
    # or deterministic pair representatives, plus full structure induction.
    if kind=="GHZ_Z":
        check=[[(0,"Z"),(n-1,"Z")],[(0,"Z"),(n//2,"Z")],[(n//2-1,"Z"),(n//2,"Z")]]
    else:check=[[(q,"Z")for q in range(n)]]
    for P in check:
        r=clifford_expectation(n,g,P)
        require(r.ideal==1 and r.modeled_flip_probability==0,"independent Pauli certificate disagrees")
    return met

class PackedWitness:
    """Streaming independently measured invariants and raw byte binding."""
    def __init__(self,width,kind,shots):
        self.n=exact_int(width,2,100_000,"bad width")
        self.kind=kind;require(kind in ("GHZ_Z","GHZ_X"),"unsupported witness")
        self.shots=exact_int(shots,1,MAX_SHOTS,"bad shots")
        self.rowbytes=(width+7)//8;self.seen=0;self.fail=0;self.ones=0
        self.sha=hashlib.sha256();self.pop=np.array([i.bit_count()for i in range(256)],dtype=np.uint8)
        # Predeclared distribution probes independent of backend sample.
        self.probes=sorted(set((j*(width-1))//15 for j in range(16)))
        self.probe_ones=np.zeros(len(self.probes),dtype=np.int64)
        self.parity_ones=np.zeros(max(0,len(self.probes)-1),dtype=np.int64)
        self.rowhashes=set()
    def consume(self,packed):
        require(isinstance(packed,np.ndarray)and packed.dtype==np.uint8 and packed.ndim==2 and packed.shape[1]==self.rowbytes and packed.shape[0]>0,"malformed packed batch")
        n=packed.shape[0];require(self.seen+n<=self.shots,"too many sample rows")
        if self.n%8:require(not np.any(packed[:,-1]>>(self.n%8)),"nonzero padding")
        self.sha.update(packed.tobytes(order="C"));self.seen+=n
        pc=self.pop[packed].sum(axis=1,dtype=np.uint64)
        self.ones+=int(pc.sum(dtype=np.uint64))
        if self.kind=="GHZ_Z":
            self.fail+=int(np.count_nonzero((pc!=0)&(pc!=self.n)))
        else:
            self.fail+=int(np.count_nonzero(pc&1))
        v=np.stack([(packed[:,q//8]>>(q%8))&1 for q in self.probes],axis=1)
        self.probe_ones+=v.sum(axis=0,dtype=np.int64)
        if self.kind=="GHZ_X":
            self.parity_ones+=(v[:,:-1]^v[:,1:]).sum(axis=0,dtype=np.int64)
            # At large width, duplicate rows are an overwhelming anomaly.
            if self.n>=64:
                for row in packed:self.rowhashes.add(hashlib.sha256(row.tobytes()).digest())
    def result(self):
        require(self.seen==self.shots and self.seen>0,"zero or incomplete actual shots")
        # A fake all-zero stream cannot satisfy unbiased selected marginals.
        # These tests are separate from violation CP and do not estimate
        # universal fidelity. Fixed alpha probes are anomaly controls.
        counts=self.probe_ones.tolist()
        if self.kind=="GHZ_X" and self.n>2:counts+=self.parity_ones.tolist()
        pvals=[float(binomtest(int(v),self.seen,0.5).pvalue)for v in counts]
        anomaly=any(p<1e-8/max(1,len(pvals))for p in pvals)
        if self.kind=="GHZ_X"and self.n>=64:anomaly|=len(self.rowhashes)!=self.seen
        return dict(shots=self.seen,measurement_sha256=self.sha.hexdigest(),logical_invariant_failures=self.fail,
                    total_measured_ones=self.ones,probes=self.probes,probe_ones=self.probe_ones.tolist(),
                    adjacent_probe_parity_ones=self.parity_ones.tolist()if self.kind=="GHZ_X"else [],
                    min_distribution_pvalue=format(min(pvals),".17g"),distribution_anomaly=bool(anomaly),
                    distinct_row_hashes=len(self.rowhashes)if self.kind=="GHZ_X"and self.n>=64 else None)

def verify_ghz(c,kind,shots,seed,executor,claimed_result=None,*,width_required=100_000,family_size=2):
    """Actual backend execution required. Executor is callable with
    (circuit, shots, seed, observer=...). A receipt alone is not admitted."""
    shots=exact_int(shots,1,MAX_SHOTS,"bad shots")
    seed=exact_int(seed,0,2**64-1,"bad seed")
    met=ghz_structure(c,kind,width_required)
    witness=PackedWitness(width_required,kind,shots)
    actual=executor(c,shots,seed,observer=witness.consume)
    require(type(actual) is dict,"backend receipt absent")
    measured=witness.result()
    require(actual.get("circuit_sha256")==sha(c),"backend receipt is wrong workload")
    for key,want in {"qubits":width_required,"shots":shots,"seed":seed,"measurement_count_per_shot":width_required,
                     "gate_count":met["gate_count"]+width_required,"toffoli_count":met["static_toffoli_like"],
                     "measurement_sha256":measured["measurement_sha256"],"total_measured_ones":measured["total_measured_ones"]}.items():
        require(type(actual.get(key)) is type(want) and actual[key]==want,"backend claim mismatch: "+key)
    if claimed_result is not None:require(canonical(actual)==canonical(claimed_result),"stored receipt disagrees with actual deterministic replay")
    ci=cp_result(measured["logical_invariant_failures"],shots,family_size)
    passed=ci["strictly_below_target"]and not measured["distribution_anomaly"]
    return dict(schema=VERSION,passed=bool(passed),scope="ideal terminal GHZ stabilizer invariants only; no physical noise/fidelity or universal statevector claim",
                circuit_sha256=sha(c),witness=kind,seed=seed,resources=met,
                active_toffoli_like_total=met["static_toffoli_like"]*shots,active_toffoli_policy="measurement-free unconditional circuit: static count times independent shots",
                raw_measurement_bits=shots*width_required,observations=measured,confidence=ci,
                ideal_mathematical_invariant_violation_probability="0",
                modeled_noise_probability=None,backend_actual_result=actual)

def verify_pinned_ghz(c,kind,shots,seed,executor,claimed_result=None,*,width_required=100_000,family_size=2):
    """Production admission wrapper: known actual backend source and version.
    The lower-level injected executor function is only a verifier unit-test
    seam and must not be used as evidence of actual execution."""
    source=inspect.getsourcefile(executor)
    require(source is not None,"executor source unavailable")
    path=Path(source).resolve()
    want=Path(__file__).resolve().parent.parent/'stabilizer'/'stabilizer_backend.py'
    require(path==want.resolve() and hashlib.sha256(path.read_bytes()).hexdigest()==PINNED_STABILIZER_SHA,
            "untrusted or altered backend source")
    require(executor.__name__=="_execute" and executor.__module__=="stabilizer_backend","unexpected executor identity")
    r=verify_ghz(c,kind,shots,seed,executor,claimed_result,width_required=width_required,family_size=family_size)
    b=r["backend_actual_result"]
    require(b.get("backend")=="stabilizer-stim-v1"and b.get("stim_version")=="1.16.0","wrong backend identity/version")
    r["backend_source_sha256"]=PINNED_STABILIZER_SHA
    return r

def verify_two_ghz(cases,executor,*,width_required=100_000,pinned=False):
    require(type(cases) in (list,tuple)and len(cases)==2,"predeclared two-witness family required")
    require({x["kind"]for x in cases}=={"GHZ_Z","GHZ_X"},"both independent complementary witnesses required")
    require(len({x["seed"]for x in cases})==2,"distinct fixed seeds required")
    check=verify_pinned_ghz if pinned else verify_ghz
    receipts=[check(x["circuit"],x["kind"],x["shots"],x["seed"],executor,x.get("result"),width_required=width_required,family_size=2)for x in cases]
    return dict(schema=VERSION,passed=all(r["passed"]for r in receipts),
                scope="workload-specific complementary GHZ invariant benchmark; no universal superiority",
                familywise_confidence="0.95",receipts=receipts)

def dense_crosscheck(width,gates,backend_state=None,backend_observables=None,tol=1e-9):
    require(type(tol) in (float,int)and 0<tol<=1e-8,"invalid tolerance")
    state=dense_state(width,gates)
    result={"width":width,"norm_error":format(abs(np.vdot(state,state).real-1),".17g")}
    if backend_state is not None:
        z=np.asarray(backend_state,dtype=complex);require(z.shape==state.shape and np.isfinite(z).all(),"backend state shape/finite mismatch")
        norm=float(np.vdot(z,z).real);require(abs(norm-1)<=tol,"backend state norm mismatch")
        inner=np.vdot(state,z);require(abs(inner)>0,"orthogonal backend state")
        aligned=z*np.conj(inner/abs(inner))
        e=float(np.max(np.abs(aligned-state)));require(e<=tol,"dense state disagreement")
        result["max_aligned_amplitude_error"]=format(e,".17g")
    if backend_observables is not None:
        require(type(backend_observables) in (list,tuple)and len(backend_observables)>0,"empty observable check")
        errs=[]
        for row in backend_observables:
            require(type(row) is dict and set(row)=={"pauli","expectation"},"bad expectation row")
            want=dense_expectation(state,row["pauli"],width)
            seen=row["expectation"];require(type(seen) in (float,int)and math.isfinite(seen),"nonfinite expectation")
            e=abs(float(seen)-want);require(e<=tol,"observable numerical disagreement");errs.append(e)
        result["max_observable_error"]=format(max(errs),".17g");result["observable_count"]=len(errs)
    require(backend_state is not None or backend_observables is not None,"allocation-only dense claim")
    result["passed"]=True
    return result
