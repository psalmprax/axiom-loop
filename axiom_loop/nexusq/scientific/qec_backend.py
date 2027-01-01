"""Bounded exact categorical MAP with lossless detector-span compression.

Native Rust is an already admitted NEXUS-QOS decoder; independent Python
original-label convolution proves the lifted distribution and corrections.
This is circuit-submodel mathematics, not physical hardware validation.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import random
import statistics
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

SCHEMA = 'nexus.scientific.operation.v1'
RESULT_SCHEMA = 'nexus.scientific.result.v1'
OPERATION = 'qec.exact_span_map'
SCOPE = 'bounded categorical independent fault locations; detector labels compressed losslessly; exact MAP on supplied model only'
MAX_SHOTS = 16_384
MAX_STATES = 4096
MAX_WORK = 4_000_000


def digest(item: Any) -> str:
    return hashlib.sha256(json.dumps(item, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def integer(v: Any, lo: int, hi: int) -> bool:
    return type(v) is int and lo <= v <= hi


def descriptor(d: int, k: int, locations: list, seed: int, shots: int) -> dict:
    params={'detector_bits':d,'logical_bits':k,'locations':locations,'seed':seed,'shots':shots}
    return {'schema':SCHEMA,'operation':OPERATION,'params':params,'input_sha256':digest(params)}


def validate(request: dict) -> tuple[int,int,list,int,int]:
    if not isinstance(request,dict) or set(request)!={'schema','operation','params','input_sha256'} or request['schema']!=SCHEMA or request['operation']!=OPERATION:
        raise ValueError('unsupported operation schema')
    p=request['params']
    if not isinstance(p,dict) or set(p)!={'detector_bits','logical_bits','locations','seed','shots'} or request['input_sha256']!=digest(p):
        raise ValueError('input identity mismatch')
    d,k,loc,seed,shots=(p[x] for x in ('detector_bits','logical_bits','locations','seed','shots'))
    if not integer(d,0,30) or not integer(k,1,4) or not integer(seed,1,2**63-1) or not integer(shots,0,MAX_SHOTS) or not isinstance(loc,list) or not 1<=len(loc)<=64:
        raise ValueError('invalid bounds')
    den_product=1;num_alts=0;clean=[]
    for row in loc:
        if not isinstance(row,list) or len(row)!=2: raise ValueError('invalid location')
        den,alts=row
        if not integer(den,1,2**64-1) or not isinstance(alts,list) or len(alts)>64:
            raise ValueError('invalid categorical location')
        weights=0;out=[]
        for a in alts:
            if not isinstance(a,list) or len(a)!=2 or not integer(a[0],0,(1<<(d+k))-1) or not integer(a[1],0,den):
                raise ValueError('invalid categorical alternative')
            weights+=a[1];out.append((a[0],a[1]))
        if weights>den:raise ValueError('categorical mass exceeds one')
        num_alts+=len(out);den_product*=den
        if den_product>=1<<128 or num_alts>2048:raise ValueError('exact arithmetic budget')
        clean.append((den,out))
    return d,k,clean,seed,shots


def basis_for(d: int, locations: list) -> list[int]:
    """Deterministic descending echelon basis of detector components only."""
    s=(1<<d)-1
    pivots={}
    for _,alts in locations:
        for m,w in alts:
            if w==0:continue
            x=m&s
            while x:
                p=x.bit_length()-1
                if p in pivots:x^=pivots[p]
                else:pivots[p]=x;break
    return [pivots[p] for p in sorted(pivots,reverse=True)]


def coordinate(x: int,basis: list[int]) -> int:
    result=0
    for i,b in enumerate(basis):
        if x>>(b.bit_length()-1)&1:
            x^=b;result|=1<<i
    if x:raise ValueError('syndrome outside certified span')
    return result


def uncoordinate(x: int,basis: list[int]) -> int:
    result=0
    for i,b in enumerate(basis):
        if x>>i&1:result^=b
    return result


def compress(d: int,basis: list[int],loc: list) -> list:
    r=len(basis);s=(1<<d)-1
    return [(den,[(coordinate(m&s,basis)|((m>>d)<<r),w) for m,w in alts if w]) for den,alts in loc]


def original_oracle(d: int,k: int,loc: list) -> dict:
    """Independent dynamic convolution using raw wide XOR labels, no quotient."""
    masses={0:1};visits=0;work=0;s=(1<<d)-1
    denominator=1
    for den,alts in loc:
        options=defaultdict(int)
        options[0]=den-sum(w for _,w in alts)
        for mask,w in alts:options[mask]+=w
        options={m:w for m,w in options.items() if w}
        nxt=defaultdict(int);visits+=len(masses)
        work+=len(options)*len(masses)
        if work>MAX_WORK:raise ValueError('independent transition budget')
        for x,mass in masses.items():
            for y,weight in options.items():nxt[x^y]+=mass*weight
        if len(nxt)>MAX_STATES:raise ValueError('independent support budget')
        masses=dict(nxt);denominator*=den
    if sum(masses.values())!=denominator:raise RuntimeError('normalization')
    groups=defaultdict(dict)
    for x,mass in masses.items():groups[x&s][x>>d]=mass
    selected={};success=0
    for mask,by_logical in groups.items():
        target=max(range(1<<k),key=lambda j:(by_logical.get(j,0),-j))
        selected[mask]=target;success+=by_logical[target]
    return {'mass':masses,'decision':selected,'den':denominator,'failure':denominator-success,
            'state_visits':visits,'transitions':work}


def load_reference(path: Path):
    spec=importlib.util.spec_from_file_location('nexus_qec_reference', path)
    if spec is None or spec.loader is None:raise ValueError('native ABI reference missing')
    ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref);return ref


def native_candidate(d:int,k:int,loc:list,lib,ref):
    basis=basis_for(d,loc);r=len(basis)
    if r+k>12:raise ValueError('syndrome rank exceeds native exact state budget')
    reduced=compress(d,basis,loc)
    code,out=ref.decode(lib,r,k,reduced,True)
    if code!=0 or out is None:raise ValueError('native exact decoder refused: '+str(code))
    # Lift every nonzero joint mass; never discard logical bits.
    lifted={uncoordinate(i&((1<<r)-1),basis)|((i>>r)<<d):w for i,w in enumerate(out['mass']) if w}
    decisions={uncoordinate(i,basis):v for i,v in enumerate(out['decision']) if any(out['mass'][i+(j<<r)] for j in range(1<<k))}
    return basis,reduced,{'mass':lifted,'decision':decisions,'den':out['den'],'failure':out['failure'],
                           'native_state_visits':out['state_visits'],'native_transitions':out['transitions']}


def load_compact(path:Path):
    import ctypes as C
    class Loc(C.Structure):
        _fields_=[('offset',C.c_uint32),('len',C.c_uint32),('denominator',C.c_uint64)]
    class Alt(C.Structure):
        _fields_=[('mask',C.c_uint64),('weight',C.c_uint64)]
    class Mass(C.Structure):
        _fields_=[('mask',C.c_uint64),('lo',C.c_uint64),('hi',C.c_uint64)]
    class Decision(C.Structure):
        _fields_=[('syndrome',C.c_uint64),('logical',C.c_uint64)]
    class Out(C.Structure):
        _fields_=[('den_lo',C.c_uint64),('den_hi',C.c_uint64),('fail_lo',C.c_uint64),('fail_hi',C.c_uint64),
                  ('support',C.c_uint32),('decisions',C.c_uint32),('visits',C.c_uint32),('transitions',C.c_uint32)]
    lib=C.CDLL(str(path.resolve()));fn=lib.nx_qec_compact
    fn.argtypes=[C.c_uint32,C.c_uint32,C.POINTER(Loc),C.c_uint32,C.POINTER(Alt),C.c_uint32,
                 C.POINTER(Mass),C.c_uint32,C.POINTER(Decision),C.c_uint32,C.POINTER(Out)]
    fn.restype=C.c_int32
    assert C.sizeof(Out)==48 and C.sizeof(Mass)==24
    return fn,Loc,Alt,Mass,Decision,Out


def compact_candidate(d:int,k:int,loc:list,compact,rank:int)->dict:
    import ctypes as C
    fn,Loc,Alt,Mass,Decision,Out=compact
    ls=[];aa=[]
    for den,alts in loc:
        ls.append(Loc(len(aa),len(alts),den));aa.extend(Alt(m,w) for m,w in alts)
    l=(Loc*len(ls))(*ls);a=(Alt*max(1,len(aa)))(*aa)
    cap=min(MAX_STATES,1<<(rank+k));mc=(Mass*cap)();dc=(Decision*cap)();o=Out()
    code=fn(d,k,l,len(ls),a,len(aa),mc,cap,dc,cap,C.byref(o))
    if code!=0:raise ValueError('compact native refused: '+str(code))
    return {'mass':{m.mask:int(m.lo)+(int(m.hi)<<64) for m in mc[:o.support]},
            'decision':{v.syndrome:v.logical for v in dc[:o.decisions]},
            'den':int(o.den_lo)+(int(o.den_hi)<<64),'failure':int(o.fail_lo)+(int(o.fail_hi)<<64),
            'state_visits':o.visits,'transitions':o.transitions}


def exact_tuple(model: dict) -> tuple:
    return model['mass'],model['decision'],model['den'],model['failure']


def matched_draws(d:int,loc:list,seed:int,shots:int,oracle:dict,native:dict) -> dict:
    rng=random.Random(seed);dmask=(1<<d)-1
    wrong=[0,0];different=0
    for _ in range(shots):
        label=0
        for den,alts in loc:
            draw=rng.randrange(den)
            for mask,w in alts:
                if draw<w:label^=mask;break
                draw-=w
        s=label&dmask;truth=label>>d
        a=oracle['decision'].get(s,0);b=native['decision'].get(s,0)
        different+=a!=b;wrong[0]+=a!=truth;wrong[1]+=b!=truth
    return {'seed':seed,'shots':shots,'baseline_failures':wrong[0],'native_failures':wrong[1],'decision_mismatches':different}


def execute(request:dict,*,library_path:Path,reference_path:Path,compact_library_path:Path|None=None)->dict:
    result={'schema':RESULT_SCHEMA,'operation':OPERATION,'source_sha256':sha(Path(__file__)),
            'backend':'NEXUS-QOS exact Rust / original-label Python oracle','scope':SCOPE,
            'verified':False,'status':'refused','metrics':{},'exact_result':None,'proof':{}}
    try:
        d,k,loc,seed,shots=validate(request)
        result['proof']['input_sha256']=request['input_sha256']
        result['proof']['native_library_sha256']=sha(library_path)
        result['proof']['native_reference_sha256']=sha(reference_path)
        ref=load_reference(reference_path);lib=ref.load(library_path)
        a=original_oracle(d,k,loc)
        basis,reduced,b=native_candidate(d,k,loc,lib,ref)
        if exact_tuple(a)!=exact_tuple(b):raise RuntimeError('independent exact native disagreement')
        # Independent Walsh character oracle over the new coordinates too.
        f=ref.fourier_reference(len(basis),k,reduced)
        fm={uncoordinate(i&((1<<len(basis))-1),basis)|((i>>len(basis))<<d):w for i,w in enumerate(f[0]) if w}
        if fm!=a['mass'] or f[2:]!=(a['den'],a['failure']):raise RuntimeError('Walsh disagreement')
        compact=None;c=None
        if compact_library_path is not None:
            compact=load_compact(compact_library_path)
            result['proof']['compact_library_sha256']=sha(compact_library_path)
            c=compact_candidate(d,k,loc,compact,len(basis))
            if exact_tuple(a)!=exact_tuple(c):raise RuntimeError('independent exact compact disagreement')
        matched=matched_draws(d,loc,seed,shots,a,b)
        if matched['decision_mismatches'] or matched['baseline_failures']!=matched['native_failures']:
            raise RuntimeError('matched decoder disagreement')
        # End-to-end compute only (including compression/ctypes/lift, excluding
        # library load and mandatory verification). Interleaved order, 7 runs.
        t_base=[];t_native=[];t_compact=[]
        for j in range(7):
            for flag in ((0,1,2) if j%2==0 else (2,1,0)) if compact else ((0,1) if j%2==0 else (1,0)):
                start=time.perf_counter_ns()
                if flag==0:original_oracle(d,k,loc)
                elif flag==1:native_candidate(d,k,loc,lib,ref)
                else:compact_candidate(d,k,loc,compact,len(basis))
                (t_base if flag==0 else t_native if flag==1 else t_compact).append(time.perf_counter_ns()-start)
        base_ns=statistics.median(t_base);native_ns=statistics.median(t_native)
        mass_rows=sorted([m,w] for m,w in a['mass'].items())
        dec_rows=sorted([s,v] for s,v in a['decision'].items())
        result.update(verified=True,status='accepted',
                      metrics={'detector_bits':d,'logical_bits':k,'detector_rank':len(basis),'native_joint_capacity':1<<(len(basis)+k),
                               'full_joint_capacity_analytic':1<<(d+k),'support':len(a['mass']),
                               'baseline_state_visits':a['state_visits'],'native_state_visits':b['native_state_visits'],
                               'baseline_transitions':a['transitions'],'native_transitions':b['native_transitions'],
                               'baseline_median_ns':base_ns,'native_median_ns':native_ns,
                               'baseline_over_native_speed':base_ns/native_ns,'runtime_raw_ns':{'baseline':t_base,'native':t_native},
                               'timing_scope':'compute only; excludes load and independent proof; Python sparse vs native Rust implementation, not hardware',
                               **matched},
                      exact_result={'failure_numerator':a['failure'],'denominator':a['den'],'masses':mass_rows,
                                    'decisions':dec_rows,'mass_sha256':digest(mass_rows),'decisions_sha256':digest(dec_rows)})
        # Guarded policy: retain sparse baseline unless a native arm
        # improves median latency by at least 5%; no performance extrapolation.
        arms={'python_sparse':base_ns,'rust_span':native_ns}
        if t_compact:
            cp=statistics.median(t_compact);arms['rust_compact']=cp
            result['metrics'].update(compact_median_ns=cp,baseline_over_compact_speed=base_ns/cp,
                                     compact_state_visits=c['state_visits'],compact_transitions=c['transitions'])
            result['metrics']['runtime_raw_ns']['compact']=t_compact
            result['proof']['compact_matches_exact']=True
        best=min(arms,key=arms.get)
        if arms[best]>.95*base_ns:best='python_sparse'
        result['metrics'].update(selected_backend=best,selected_over_baseline_speed=base_ns/arms[best],
                                 timing_guard='median compute at least 5% faster, exact equality; no promotion if not')
        result['proof'].update({'method':'original-label exact integer convolution + independent Walsh + matched draws',
                                'basis':basis,'all_mass_and_decision_equal':True,'normalization':True,
                                'reconstructed_original_labels':True,'exact_backend_improves_error':False})
    except (ValueError,KeyError,TypeError,OverflowError,OSError,RuntimeError,AssertionError) as exc:
        result.update(status='refused',verified=False,metrics={},exact_result=None)
        result['proof']['reason']=str(exc)
    return result
