"""Objective-directed exact NEXUS-Q host admission, using typed native frontend.

No eval, user imports, arbitrary verification plugins or approximate equivalence.
The compiler's native proposal is not an APEDP certification. Every selected
candidate must pass the external exact full-column APEDP checker.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import heapq
import importlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from time import perf_counter

from .language import Program, compile_source, canonical, ARITY
from .optimizer import optimize as adjacent_optimize

SCHEMA="nexus-q/objective-discovery/v1"
OBJECTIVES={1:"toffoli_count",2:"peak_workspace",3:"execution_cost"}
CONSTRAINTS=("mathematical_equivalence","quantum_phase","output_contract")
OPS=("","H","X","Y","Z","S","SDG","T","TDG","CX","CZ","SWAP","CCX","CCZ")
MAX_BUDGET=128
MAX_QUEUE=4096
MAX_INSPECTIONS=128*64*64
MAX_CHECKPOINT=4*1024*1024
APEDP_NAMES=("apedp_dyn.omega_qdc_unitary","apedp_dyn.omega_qdc_certificate")
# Exact independently inspected/replayed source pairs; mixed revisions refused.
APEDP_PINS={
    ("74cee4abfad2c052ea4cb97894f36de2deee50f58765c79ec4e594cdc7f8f71b",
     "1aacafe07291d9506647874af55cc91484dd329be4c0831a12c93c3eb9b3e375"):
        "5816c65833db903f9b93568b71e165eb7bf28f36",
    ("82b2a85eac32dd858b8bcd99c61cdc9cbaf7cb35ebf47f8d45b2479e9d8a4fb4",
     "341db6ae188d508b7842f27fe4b13005c4fdf254158b964cfc11716d1e44e83f"):
        "a26216c1141a277ed43ed59258efac96365891ba",
}

class DiscoveryError(ValueError): pass

class NativeGate(ctypes.Structure):
    _fields_=[("op",ctypes.c_uint8),("a",ctypes.c_uint8),("b",ctypes.c_uint8),("c",ctypes.c_uint8)]

class NativeCompiled(ctypes.Structure):
    _fields_=[("width",ctypes.c_uint32),("ngates",ctypes.c_uint32),
              ("original_ngates",ctypes.c_uint32),("rewrites",ctypes.c_uint32),
              ("copies",ctypes.c_uint64),("gates",NativeGate*64)]

class NativePlan(ctypes.Structure):
    _fields_=[("version",ctypes.c_uint32),("budget",ctypes.c_uint32),
              ("objective_count",ctypes.c_uint32),("objectives",ctypes.c_uint32*3),
              ("constraints",ctypes.c_uint32),("verifier",ctypes.c_uint32)]

class NativeDiscovery(ctypes.Structure):
    _fields_=[("plan",NativePlan),("baseline",NativeCompiled),("native_candidate",NativeCompiled)]

assert ctypes.sizeof(NativeDiscovery)==592

def digest(value):return hashlib.sha256(canonical(value)).hexdigest()

def _source_bytes(value):
    if type(value) is str:
        try:value=value.encode("ascii")
        except UnicodeError as e:raise DiscoveryError("ASCII source required") from e
    if type(value) is not bytes or not 1<=len(value)<=4096:raise DiscoveryError("native source bytes budget 1..4096")
    return value

def _program(native,original):
    if not 1<=native.width<=64 or native.ngates>64 or native.original_ngates!=len(original.gates):
        raise DiscoveryError("invalid native descriptor")
    gates=[]
    for i,g in enumerate(native.gates):
        if i>=native.ngates:
            if (g.op,g.a,g.b,g.c)!=(0,0,0,0):raise DiscoveryError("nonzero descriptor padding")
            continue
        if not 1<=g.op<len(OPS):raise DiscoveryError("invalid native gate")
        op=OPS[g.op];arity=ARITY[op];args=(g.a,g.b,g.c)
        if any(args[arity:]):raise DiscoveryError("invalid operand padding")
        gates.append((op,*args[:arity]))
    p=Program(original.name,native.width,tuple(gates),native.copies or None)
    if (p.width,p.copies)!=(original.width,original.copies):raise DiscoveryError("native output contract mismatch")
    return p

def native_compile(policy,circuit,library):
    policy,circuit=_source_bytes(policy),_source_bytes(circuit)
    path=Path(library).resolve()
    if not path.is_file():raise DiscoveryError("trusted native discovery library unavailable")
    try:
        lib=ctypes.CDLL(str(path));f=lib.nx_discover_compile
    except (OSError,AttributeError) as e:raise DiscoveryError("trusted native discovery ABI unavailable") from e
    f.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32,ctypes.POINTER(NativeDiscovery)]
    f.restype=ctypes.c_int32
    out=NativeDiscovery()
    a=ctypes.create_string_buffer(policy);b=ctypes.create_string_buffer(circuit)
    rc=f(a,len(policy),b,len(circuit),ctypes.byref(out))
    if rc!=0:raise DiscoveryError({1:"invalid native request",2:"invalid discover grammar or unsupported constraint/verifier/budget",3:"invalid circuit"}.get(rc,"native discovery refused"))
    q=out.plan
    names=tuple(OBJECTIVES.get(v) for v in q.objectives[:q.objective_count])
    if (q.version,q.constraints,q.verifier)!=(1,7,1) or not 1<=q.budget<=MAX_BUDGET or not 1<=q.objective_count<=3 or None in names or len(set(names))!=len(names) or any(q.objectives[q.objective_count:]):
        raise DiscoveryError("invalid typed native plan")
    # Independent existing host language parser guards binding and interface.
    original=compile_source(circuit.decode("ascii"))
    baseline=_program(out.baseline,original)
    if baseline!=original or out.baseline.rewrites!=0:raise DiscoveryError("native/host original IR disagreement")
    candidate=_program(out.native_candidate,original)
    if len(candidate.gates)>len(original.gates):raise DiscoveryError("native candidate exceeds bound")
    return {"objectives":names,"constraints":CONSTRAINTS,"budget":q.budget,"verifier":"APEDP"},original,candidate,hashlib.sha256(path.read_bytes()).hexdigest()

def metrics(program):
    # Declared logical resource model. Peak logical wires includes untouched
    # allocated wires. No ancillary allocation is permitted in this grammar.
    return {"toffoli_count":sum(g[0]=="CCX" for g in program.gates),
            "peak_workspace":program.width,"execution_cost":len(program.gates),
            "ccz_count":sum(g[0]=="CCZ" for g in program.gates)}

def lower_native(gates):
    """Emit APEDP native H,S,SDG,T,TDG,X,Z,CX; APEDP validates phase exactly.

    The CCX decomposition is checked as part of every complete basis-column
    replay, not trusted as a shortcut to equivalence.
    """
    for op,*q in gates:
        if op=="Y":
            yield ("SDG",q[0]);yield ("X",q[0]);yield ("S",q[0])
        elif op=="CZ":
            a,b=q;yield ("H",b);yield ("CX",a,b);yield ("H",b)
        elif op=="SWAP":
            a,b=q;yield ("CX",a,b);yield ("CX",b,a);yield ("CX",a,b)
        elif op in ("CCX","CCZ"):
            a,b,t=q
            if op=="CCZ":yield ("H",t)
            yield ("H",t);yield ("CX",b,t);yield ("TDG",t);yield ("CX",a,t)
            yield ("T",t);yield ("CX",b,t);yield ("TDG",t);yield ("CX",a,t)
            yield ("T",b);yield ("T",t);yield ("H",t);yield ("CX",a,b)
            yield ("T",a);yield ("TDG",b);yield ("CX",a,b)
            if op=="CCZ":yield ("H",t)
        else:yield (op,*q)

def _apedp():
    identity={}
    try:
        # The trusted installed package is selected via its ordinary import
        # environment, never by a path or backend supplied in the NQL text.
        for name in APEDP_NAMES:
            spec=importlib.util.find_spec(name)
            if not spec or not spec.origin or not Path(spec.origin).is_file():
                raise DiscoveryError("APEDP verifier source unavailable")
            identity[name]=hashlib.sha256(Path(spec.origin).read_bytes()).hexdigest()
        pin=APEDP_PINS.get(tuple(identity[name] for name in APEDP_NAMES))
        if not pin:raise DiscoveryError("APEDP exact source revision not admitted; no candidate promoted")
        mod=importlib.import_module(APEDP_NAMES[0]);dep=importlib.import_module(APEDP_NAMES[1])
    except ImportError as e:raise DiscoveryError("APEDP verifier unavailable; no candidate promoted") from e
    for m in (mod,dep):
        f=getattr(m,"__file__",None)
        if not f or hashlib.sha256(Path(f).read_bytes()).hexdigest()!=identity[m.__name__]:
            raise DiscoveryError("APEDP verifier source changed while loading")
    return mod,{"commit":pin,"files":identity}


def verify_apedp(original,candidate,mod):
    if type(original) is not Program or type(candidate) is not Program:raise DiscoveryError("validated Program objects required")
    if (original.name,original.width,original.copies)!=(candidate.name,candidate.width,candidate.copies):
        raise DiscoveryError("output contract changed")
    if not 1<=original.width<=6 or len(original.gates)>64 or len(candidate.gates)>64:
        raise DiscoveryError("APEDP full-unitary native search supports width 1..6 and <=64 gates")
    lowered=tuple(lower_native(candidate.gates))
    p={"schema":"axiom.qdc.unitary/v1","mode":"source","qubits":original.width,
       "width":original.width,"gates":[list(g) for g in original.gates]}
    cert=mod.verify(p,candidate.width,lowered)
    if cert.get("status")!="EXACT_CLIFFORD_T_SUBSPACE" or cert.get("columns")!=1<<original.width or cert.get("clean_ancillas")!=0:
        raise DiscoveryError("APEDP full-column certificate contract")
    return {"status":"CERTIFIED","scope":"all computational basis columns, exact global phase and width/copies/terminal-Z contract",
            "candidate_sha256":candidate.digest,"apedp":cert}

_PHASE={"T":1,"S":2,"Z":4,"SDG":6,"TDG":7}
_UNPHASE={v:k for k,v in _PHASE.items()}

def _pair(a,b):
    if a[1:]==b[1:] and a[0] in _PHASE and b[0] in _PHASE:
        exponent=(_PHASE[a[0]]+_PHASE[b[0]])%8
        if exponent==0:return ()
        if exponent in _UNPHASE:return ((_UNPHASE[exponent],*a[1:]),)
    if a[0]!=b[0]:return None
    if a[0] in {"H","X","Y","CX"} and a==b:return ()
    if a[0] in {"CZ","CCZ","SWAP"} and set(a[1:])==set(b[1:]):return ()
    if a[0]=="CCX" and a[-1]==b[-1] and set(a[1:-1])==set(b[1:-1]):return ()
    return None

def _children(p,work):
    gates=p.gates
    for i,a in enumerate(gates):
        for j in range(i+1,len(gates)):
            if work[0]>=MAX_INSPECTIONS:return
            work[0]+=1
            b=gates[j];pair=_pair(a,b)
            if pair is not None:
                yield Program(p.name,p.width,gates[:i]+pair+gates[i+1:j]+gates[j+1:],p.copies)
            if set(a[1:])&set(b[1:]):break

def _pareto(new,old,objectives):
    # Protect all three objectives plus CCZ even when not requested; a
    # reduction in CCX must not silently trade into more CCZ primitives.
    return all(new[k]<=old[k] for k in old) and any(new[k]<old[k] for k in objectives)

def _read_checkpoint(path):
    if path is None or not path.exists():return None
    with path.open("rb") as f:raw=f.read(MAX_CHECKPOINT+1)
    if len(raw)>MAX_CHECKPOINT:raise DiscoveryError("checkpoint size budget")
    try:return json.loads(raw)
    except (ValueError,TypeError) as e:raise DiscoveryError("invalid checkpoint JSON") from e

def _save_checkpoint(path,data):
    if path is None:return
    payload=json.dumps(data,sort_keys=True,indent=2,allow_nan=False).encode("ascii")
    if len(payload)>MAX_CHECKPOINT:raise DiscoveryError("checkpoint size budget")
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".nql-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(payload);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
        if hasattr(os,"O_DIRECTORY"):
            directory=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(directory)
            finally:os.close(directory)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def discover(policy,circuit,library,*,checkpoint=None):
    """Serialise resumable objective campaigns on a dedicated checkpoint lock."""
    if checkpoint is None:return _discover_locked(policy,circuit,library,checkpoint=None)
    try:import fcntl
    except ImportError as e:raise DiscoveryError("checkpoint locking unavailable on this host") from e
    path=Path(checkpoint)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.with_suffix(path.suffix+".lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return _discover_locked(policy,circuit,library,checkpoint=path)


def _discover_locked(policy,circuit,library,*,checkpoint=None):
    """Budget includes baseline and each distinct APEDP-checked candidate.

    Resume reconstructs and independently replays the prior deterministic
    prefix before extending it. Replayed proofs are counted separately from
    fresh search evaluations; neither is represented as free computation.
    """
    started=perf_counter()
    plan,original,native,library_sha=native_compile(policy,circuit,library)
    if original.width>6:raise DiscoveryError("APEDP exact full-column search supports at most six data qubits")
    mod,identity=_apedp()
    contract={"schema":SCHEMA,"objectives":list(plan["objectives"]),"constraints":list(CONSTRAINTS),
              "verifier":"APEDP","original_sha256":original.digest,"native_library_sha256":library_sha,
              "apedp_sources":identity,"search_revision":"bounded-pareto-v1"}
    binding=digest(contract);path=Path(checkpoint) if checkpoint is not None else None
    prior=_read_checkpoint(path)
    old=[]
    if prior is not None:
        if (type(prior) is not dict or set(prior)!={"schema","binding","history"} or prior["schema"]!=SCHEMA or prior["binding"]!=binding
            or type(prior["history"]) is not list or not 1<=len(prior["history"])<=plan["budget"]):
            raise DiscoveryError("stale/malformed checkpoint, budget below saved prefix, or verifier/source change")
        old=prior["history"]
    queue=[];seen=set();history=[];work=[0];incumbent=None;best=None
    def enqueue(p,origin):
        if p.digest in seen or len(seen)>=MAX_QUEUE:return
        seen.add(p.digest)
        m=metrics(p);key=tuple(m[x] for x in plan["objectives"])
        heapq.heappush(queue,(key,p.digest,origin,p))
    # Baseline must be independently certified before any candidate is promoted.
    enqueue(original,"baseline")
    def record(p,origin):
        nonlocal incumbent,best
        m=metrics(p)
        try:
            proof=verify_apedp(original,p,mod)
        except (ValueError,ArithmeticError) as e:
            if incumbent is None:raise DiscoveryError("APEDP rejected original baseline") from e
            proof={"status":"REFUSED","reason":str(e),"candidate_sha256":p.digest}
        status=proof["status"]
        promote=status=="CERTIFIED" and (incumbent is None or _pareto(m,best,plan["objectives"]))
        row={"candidate":p.to_dict(),"origin":origin,"metrics":m,"proof":proof,"promoted":promote}
        i=len(history)
        if i<len(old) and canonical(row)!=canonical(old[i]):raise DiscoveryError("checkpoint replay disagreement; no promotion")
        history.append(row)
        # Never rewrite an existing checkpoint until its whole stored prefix
        # was independently replayed. Each subsequently checked row is atomic.
        if i>=len(old):_save_checkpoint(path,{"schema":SCHEMA,"binding":binding,"history":history})
        if promote:incumbent=p;best=m
        if status=="CERTIFIED":
            # Budgeted native incumbent and existing host adjacent proof path,
            # then bounded recursive exact local candidates in objective order.
            for child in _children(p,work):enqueue(child,"recursive-local-rewrite")
        return row
    if not queue:raise DiscoveryError("missing baseline")
    _,_,origin,p=heapq.heappop(queue);record(p,origin)
    # Native compile already uses exact proof replay and a Pareto rule, but APEDP
    # remains mandatory before admission. Do not construct alternatives if budget=1.
    if plan["budget"]>1:
        enqueue(native,"native-verified-rewrite")
        adjacent,_=adjacent_optimize(original);enqueue(adjacent,"existing-adjacent-optimizer")
    while len(history)<plan["budget"] and queue:
        _,_,origin,p=heapq.heappop(queue);record(p,origin)
    if len(history)<len(old):raise DiscoveryError("checkpoint prefix no longer reproducible")
    if incumbent is None:raise DiscoveryError("no verified incumbent")
    assert history[0]["promoted"] and history[0]["origin"]=="baseline"
    return {"schema":SCHEMA,"binding":binding,"contract":contract,"policy_sha256":hashlib.sha256(_source_bytes(policy)).hexdigest(),
            "budget":plan["budget"],"evaluated":len(history),"fresh_evaluations":len(history)-len(old),
            "replayed_evaluations":len(old),"rewrite_inspections":work[0],"distinct_generated":len(seen),
            "search_status":"BUDGET_EXHAUSTED" if queue else ("GENERATION_BOUND" if len(seen)>=MAX_QUEUE or work[0]>=MAX_INSPECTIONS else "BOUNDED_GRAMMAR_EXHAUSTED"),
            "status":"PROMOTED" if incumbent.digest!=original.digest else "RETAINED_BASELINE",
            "original":original.to_dict(),"selected":incumbent.to_dict(),"baseline_metrics":metrics(original),"selected_metrics":best,
            "native_proposal_sha256":native.digest if plan["budget"]>1 else None,
            "native_proposal_metrics":metrics(native) if plan["budget"]>1 else None,
            "native_proposal_evaluated":plan["budget"]>1 and any(x["proof"]["candidate_sha256"]==native.digest for x in history),
            "history":history,"wall_seconds":perf_counter()-started,
            "scope":"host APEDP exact full-unitary (global phase included), bounded logical cost; not total hardware execution cost or global optimum"}

FIELD_SIGNATURE={
    "name":"field_multiply","inputs":["GF<4096>","GF<4096>"],"output":"GF<4096>",
    "ensure":"result == a * b","minimize":["quantum_gates","ancilla_qubits","computational_cost"],"certify":"exact",
}
FIELD_ADAPTER_SHA256="0b9e94b7b8a9e2d1f11e37c2af397d55087aed8074b22bbbff866c3c393aaf09"
FIELD_NATIVE_SHA256="f3f66a4154eed8159e386cb7b2282c800cf6989e3d3d4e61139546fd58994cc1"

class NativeFieldPlan(ctypes.Structure):
    _fields_=[(s,ctypes.c_uint32) for s in ("version","field_size","modulus","input_count","objective_mask","certify","pure_zero_target")]

def parse_field(policy,library):
    policy=_source_bytes(policy)
    try:lib=ctypes.CDLL(str(Path(library).resolve()));f=lib.nx_discover_field_plan
    except (OSError,AttributeError) as e:raise DiscoveryError("trusted native field frontend unavailable") from e
    f.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.POINTER(NativeFieldPlan)];f.restype=ctypes.c_int32
    out=NativeFieldPlan();src=ctypes.create_string_buffer(policy)
    if f(src,len(policy),ctypes.byref(out))!=0:
        raise DiscoveryError("unsupported field objective grammar; only exact GF<4096> multiplication admitted")
    expected=(1,4096,0x1053,2,7,1,1)
    if tuple(getattr(out,k) for k,_ in out._fields_)!=expected:
        raise DiscoveryError("native field descriptor mismatch")
    return FIELD_SIGNATURE.copy()

def discover_field(policy,library,*,repo_root,checkpoint,binary,trials=20000,rounds=1):
    """Dispatch only the fully parsed fixed field signature to pinned exact adapter.

    The quantum map is reversible dirty-target accumulation; pure field
    multiplication is the zero-initialized target specialization.
    """
    signature=parse_field(policy,library)
    if type(trials) is not int or not 1<=trials<=100000 or type(rounds) is not int or not 1<=rounds<=10:
        raise DiscoveryError("field native work budget")
    root=Path(repo_root).resolve()
    adapter=root/"research/nexus-os/v02/tools/objective_field_synthesis.py"
    native=root/"research/nexus-os/v02/rust/objective_field.rs"
    if not adapter.is_file() or not native.is_file() or hashlib.sha256(adapter.read_bytes()).hexdigest()!=FIELD_ADAPTER_SHA256 or hashlib.sha256(native.read_bytes()).hexdigest()!=FIELD_NATIVE_SHA256:
        raise DiscoveryError("field synthesis source-pinned adapter unavailable; no candidate promoted")
    if checkpoint is None:raise DiscoveryError("field synthesis requires an explicit durable checkpoint path")
    path=Path(binary).resolve()
    if not path.is_file():raise DiscoveryError("trusted field synthesis executable unavailable")
    spec=importlib.util.spec_from_file_location("nql_pinned_field_synthesis",adapter)
    if spec is None or spec.loader is None:raise DiscoveryError("field adapter loader unavailable")
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    if canonical(mod.SIGNATURE)!=canonical(signature):raise DiscoveryError("field signature mismatch")
    state=mod.run(root,Path(checkpoint),path,trials,rounds,objective=signature)
    if not mod.verify(state["best_gates"]):raise DiscoveryError("final independent field certificate rejected")
    verification=mod.fresh_verify(state["best_gates"])
    return {"schema":"nexus-q/objective-field-discovery/v1","policy_sha256":hashlib.sha256(_source_bytes(policy)).hexdigest(),
            "native_library_sha256":hashlib.sha256(Path(library).read_bytes()).hexdigest(),
            "signature":signature,"modulus":0x1053,
            "embedding":"(a,b,z) -> (a,b,z XOR a*b), pure result requires z=0",
            "pure_output_initial_target":0,"proof":"exact Boolean ANF over all arbitrary input and target bits",
            "baseline":state["baseline"],"selected_cost":state["best_cost"],"selected_sha256":state["best_sha256"],
            "selected_gates":state["best_gates"],"source_hashes":state["source_hashes"],
            "generation":state["generation"],"history":state["history"],"requested_trials_per_round":trials,
            "requested_rounds":rounds,"verification":verification,
            "scope":"fixed exact GF4096 multiplication, not general discovery or hardware execution"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy",type=Path);parser.add_argument("circuit",nargs="?",type=Path)
    parser.add_argument("--native-library",required=True,type=Path);parser.add_argument("--checkpoint",type=Path);parser.add_argument("--receipt",type=Path)
    parser.add_argument("--field-repo-root",type=Path);parser.add_argument("--field-binary",type=Path)
    parser.add_argument("--field-trials",type=int,default=20000);parser.add_argument("--field-rounds",type=int,default=1)
    args=parser.parse_args()
    def read(path):
        with path.open("rb") as f:return f.read(4097)
    try:
        if args.circuit is None:
            if args.field_repo_root is None or args.field_binary is None:raise DiscoveryError("field objective requires --field-repo-root and --field-binary; circuit objective requires a circuit")
            report=discover_field(read(args.policy),args.native_library,repo_root=args.field_repo_root,checkpoint=args.checkpoint,
                                  binary=args.field_binary,trials=args.field_trials,rounds=args.field_rounds)
        else:
            if args.field_repo_root is not None or args.field_binary is not None:raise DiscoveryError("field configuration incompatible with circuit input")
            report=discover(read(args.policy),read(args.circuit),args.native_library,checkpoint=args.checkpoint)
        body=json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n"
        if args.receipt:args.receipt.write_text(body)
        print(body,end="")
    except (ValueError,ArithmeticError,ImportError,OSError) as exc:parser.exit(2,f"discover: {exc}\n")

if __name__=="__main__":main()
