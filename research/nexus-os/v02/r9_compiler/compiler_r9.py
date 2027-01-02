"""R9 exact host compiler: stronger portfolio baseline plus signed local synthesis."""
from __future__ import annotations

import hashlib
import itertools
import json
import subprocess
import time
from pathlib import Path
from typing import Any

import compiler_backend as incumbent


def gates_from_native(p, native: Path, budget: int):
    rows = [f'{p.width} {len(p.gates)} {budget}']
    rows.extend(' '.join(map(str, g)) for g in p.gates)
    proc = subprocess.run([str(native.resolve())], input='\n'.join(rows)+'\n',
                          text=True, capture_output=True, check=True, timeout=10)
    data = iter(proc.stdout.splitlines())
    for line in data:
        i,j,n = map(int,line.split())
        if not 0<=i<j<=len(p.gates) or not 0<=n<=4:
            raise ValueError('invalid native proposal window')
        replacement=[]
        for _ in range(n):
            op,*q=next(data).split()
            replacement.append((op,*map(int,q)))
        yield 'rust-monomial-exact-window',incumbent.program(p,p.gates[:i]+tuple(replacement)+p.gates[j:])


def h_conjugation(p):
    """H conjugation across a supported block; exact proof still mandatory."""
    g=p.gates
    for i,a in enumerate(g):
        if a[0]!='H':continue
        q=a[1];body=[]
        for j in range(i+1,min(len(g),i+9)):
            x=g[j];op=x[0]
            if q not in x[1:]:
                body.append(x);continue
            if op=='H':
                yield 'hadamard-exact-conjugation',incumbent.program(p,g[:i]+tuple(body)+g[j+1:])
                break
            if op in ('X','Z'):
                body.append(('Z' if op=='X' else 'X',q))
            elif op=='CX' and x[-1]==q:
                body.append(('CZ',x[1],q))
            elif op=='CZ':
                body.append(('CX',next(w for w in x[1:] if w!=q),q))
            elif op=='CCX' and x[-1]==q:
                body.append(('CCZ',*x[1:]))
            elif op=='CCZ':
                body.append(('CCX',*(w for w in x[1:] if w!=q),q))
            else:break


def swap_conjugation(p):
    """Swap frame transport for arbitrary interior operations."""
    g=p.gates
    for i,a in enumerate(g):
        if a[0]!='SWAP':continue
        u,v=a[1:]
        t={u:v,v:u}
        body=[]
        for j in range(i+1,min(len(g),i+9)):
            x=g[j]
            if x[0]=='SWAP' and set(x[1:])=={u,v}:
                yield 'swap-frame-exact-conjugation',incumbent.program(p,g[:i]+tuple(body)+g[j+1:])
                break
            body.append((x[0],*(t.get(w,w) for w in x[1:])))


def optimize(request:dict,*,library:Path,geo_driver:Path,native_search:Path)->dict:
    result={'schema':incumbent.RESULT,'operation':incumbent.OP,
            'source_sha256':incumbent.file_sha(__file__),'input_sha256':request.get('input_sha256') if isinstance(request,dict) else None,
            'backend':'R9 exact native monomial + strongest prior LOOP/GEO/GTC/APEDP portfolio',
            'scope':'host bounded width 1..4 full signed unitary, not hardware execution',
            'verified':False,'status':'refused','metrics':{},'exact_result':None,'proof':{}}
    try:
        p,budget=incumbent.parse(request)
        start=time.perf_counter()
        old=incumbent.run_operation(request,library=library,geo_driver=geo_driver)
        previous=incumbent.Program.from_dict(old['exact_result'])
        old_metric=incumbent.metrics(previous)
        if old_metric!=old['metrics']['selected'] or not old['verified']:
            raise ValueError('unverified incumbent')
        old_elapsed=time.perf_counter()-start
        best=previous;best_metric=old_metric
        seen={best.digest};records=[];promoted=[]
        while len(records)<budget:
            updated=False
            gen=itertools.chain(h_conjugation(best),swap_conjugation(best),gates_from_native(best,Path(native_search),min(64,budget-len(records))))
            for route,c in gen:
                if c.digest in seen:continue
                seen.add(c.digest)
                m=incumbent.metrics(c)
                row={'route':route,'candidate_digest':c.digest,'metrics':m,'status':'resource_refused'}
                if incumbent.dominates(m,best_metric):
                    # Independent exact Q(sqrt2,i) operator replay + actual APEDP
                    # after each proposal; neither native dictionary nor metrics is authority.
                    try:
                        independent=incumbent.exact_equivalence(p,c)
                        proof=incumbent.fullproof(p,c)
                        if not independent['full_operator_equal']:raise ValueError('signed operator mismatch')
                    except (ValueError,ArithmeticError,incumbent.NativeRefusal) as e:
                        row.update(status='exact_refused',reason=str(e))
                    else:
                        row.update(status='promoted',proof_sha256=incumbent.sha(proof),independent_exact=independent)
                        best=c;best_metric=m;updated=True;promoted.append(c.digest)
                records.append(row)
                if updated or len(records)>=budget:break
            if not updated:break
        proof=incumbent.fullproof(p,best)
        exact=incumbent.exact_equivalence(p,best)
        if not exact['full_operator_equal']:raise ValueError('final exact mismatch')
        if best.digest!=previous.digest and not incumbent.dominates(best_metric,old_metric):
            raise ValueError('final resource tradeoff declined')
        result.update(status='promoted' if best.digest!=previous.digest else 'retained_incumbent',verified=True,
                      exact_result=best.to_dict(),
                      metrics={'raw':incumbent.metrics(p),'strongest_v8_incumbent':old_metric,'selected':best_metric,
                               'prior_wall_s':old_elapsed,'total_wall_s':time.perf_counter()-start,
                               'new_candidate_inspections':len(records),'promotions':len(promoted)},
                      proof={'prior_result_digest':incumbent.sha(old['exact_result']),'prior_result':old['exact_result'],
                             'prior_sources':old['proof']['sources'],'prior_signed_proof':old['proof']['apedp_signed_unitary'],
                             'apedp_signed_unitary':proof,'independent_exact':exact,
                             'native_search_sha256':incumbent.file_sha(native_search),'native_source_sha256':incumbent.file_sha(Path(__file__).with_name('monomial.rs')),
                             'incumbent_backend_sha256':incumbent.file_sha(incumbent.__file__),'routes':records})
    except (ValueError,ArithmeticError,TypeError,KeyError,AttributeError,OSError,subprocess.SubprocessError,incumbent.NativeRefusal,StopIteration) as exc:
        result.update(status='refused',verified=False,exact_result=None,metrics={},proof={'reason':str(exc)})
    return result


TARGET_SCHEMA='nexus.quantum.target-capability.v1'
def target(width:int,gates:list,gate_limit:int,depth_limit:int)->dict:
    p={'schema':TARGET_SCHEMA,'width':width,'native_operations':gates,'gate_limit':gate_limit,
       'depth_limit':depth_limit,'phase_contract':'exact_global_and_relative'}
    return {**p,'target_sha256':incumbent.sha(p)}


def admit_target(original_request:dict,candidate:dict,capability:dict)->dict:
    """Check declared target operation/operand support and exact unitary.
    No calibration, scheduling, physical transpilation, or device execution.
    """
    out={'schema':'nexus.quantum.target-admission.v1','status':'refused','verified':False,
         'scope':'declared hardware-neutral capability only, not hardware/device validation','metrics':{},'proof':{}}
    try:
        if not isinstance(capability,dict) or set(capability)!={'schema','width','native_operations','gate_limit','depth_limit','phase_contract','target_sha256'}:
            raise ValueError('capability schema')
        if capability['schema']!=TARGET_SCHEMA or capability['phase_contract']!='exact_global_and_relative' or incumbent.sha({k:v for k,v in capability.items() if k!='target_sha256'})!=capability['target_sha256']:
            raise ValueError('capability identity/phase contract')
        width=capability['width'];gl=capability['gate_limit'];dl=capability['depth_limit'];ops=capability['native_operations']
        if type(width) is not int or not 1<=width<=4 or type(gl) is not int or not 0<=gl<=64 or type(dl) is not int or not 0<=dl<=64 or not isinstance(ops,list) or len(ops)>256:
            raise ValueError('capability bounds')
        allowed=set()
        for row in ops:
            if not isinstance(row,list):raise ValueError('capability row')
            one=incumbent.Program('cap',width,(tuple(row),)).gates[0]
            allowed.add(one)
        if len(allowed)!=len(ops):raise ValueError('duplicate capability operation')
        original,_=incumbent.parse(original_request)
        p=incumbent.Program.from_dict(candidate)
        if p.width!=width or original.width!=width:raise ValueError('capability wire mismatch')
        if any(g not in allowed for g in p.gates):raise ValueError('operation/placement not supported')
        m=incumbent.metrics(p)
        if m['gates']>gl or m['logical_depth']>dl:raise ValueError('capability resource limit')
        proof=incumbent.fullproof(original,p);independent=incumbent.exact_equivalence(original,p)
        if not independent['full_operator_equal']:raise ValueError('signed unitary mismatch')
        out.update(status='admitted',verified=True,metrics=m,
                   proof={'target_sha256':capability['target_sha256'],'input_sha256':original_request['input_sha256'],
                          'exact_candidate_sha256':p.digest,'apedp_signed_unitary':proof,'independent_exact':independent,
                          'native_operation_placement_checked':True})
    except (ValueError,ArithmeticError,TypeError,KeyError,AttributeError,incumbent.NativeRefusal) as exc:
        out['proof']={'reason':str(exc)}
    return out
