"""R11 structural compiler with per-request exact proof memoization."""
from __future__ import annotations

import itertools
import time
from pathlib import Path
import subprocess

import compiler_backend as old
import compiler_r9 as r9
import compiler_r10 as r10
import structural


class Memo:
    """Only immutable program pairs inside this invocation; never shared proof trust."""
    def __init__(self,p):
        self.p=p;self.proofs={};self.prior_proofs={};self.metrics_cache={}
        self.proof_evals=0;self.proof_hits=0;self.metric_evals=0;self.metric_hits=0

    def metrics(self,p):
        key=p.digest
        if key in self.metrics_cache:self.metric_hits+=1;return self.metrics_cache[key]
        m=old.metrics(p);self.metric_evals+=1;self.metrics_cache[key]=m;return m

    def certify(self,p):
        key=(self.p.digest,p.digest)
        if key in self.proofs:self.proof_hits+=1;return self.proofs[key]
        independent=old.exact_equivalence(self.p,p)
        proof=self.prior_proofs.pop(key,None)
        if proof is None:proof=old.fullproof(self.p,p);self.proof_evals+=1
        else:self.proof_hits+=1
        if not independent['full_operator_equal']:raise ValueError('signed operator mismatch')
        self.proofs[key]=(proof,independent)
        return proof,independent

    def admit_prior(self,p,proof):
        # The actual earlier portfolio has already produced this exact APEDP
        # certificate in the same call. Bind all identities, and independently
        # verify exact full operator now rather than repeating APEDP unchanged.
        if (proof.get('candidate_sha256')!=p.digest or proof.get('status')!='CERTIFIED' or
            proof['apedp'].get('columns')!=1<<p.width or proof['apedp'].get('clean_ancillas')!=0):
            raise ValueError('prior proof identity')
        # Defer independent operator replay until this exact prior candidate
        # is actually selected as a stage fallback; no need to reprove a
        # superseded seed that is not used as an accepted R11 result.
        self.prior_proofs[(self.p.digest,p.digest)]=proof

    def stats(self):
        return {k:getattr(self,k) for k in ('proof_evals','proof_hits','metric_evals','metric_hits')}


def proposals(p,session,budget,mode):
    if mode==0:
        yield from r9.h_conjugation(p);yield from r9.swap_conjugation(p)
        yield from r10._lazy(session,p,budget,0)
    elif mode==1:yield from r10._lazy(session,p,budget,1)
    else:
        for route,g in itertools.chain(structural.conjugate_candidates(p),structural.block_candidates(p)):
            if len(g)<=old.MAX_GATES:yield route,old.program(p,g)


def search(seed,session,budget,mode,memo):
    best=seed;bm=memo.metrics(best);seen={best.digest};records=[]
    while len(records)<budget:
        updated=False
        for route,c in proposals(best,session,min(64,budget-len(records)),mode):
            if c.digest in seen:continue
            seen.add(c.digest)
            m=memo.metrics(c);row={'route':route,'candidate_digest':c.digest,'metrics':m,'status':'resource_refused'}
            if old.dominates(m,bm):
                try:proof,independent=memo.certify(c)
                except (ValueError,ArithmeticError,old.NativeRefusal) as exc:row.update(status='exact_refused',reason=str(exc))
                else:
                    row.update(status='promoted',proof_sha256=old.sha(proof),independent_exact=independent)
                    best=c;bm=m;updated=True
            records.append(row)
            if updated or len(records)>=budget:break
        if not updated:break
    return best,bm,records


def optimize(request,*,library:Path,geo_driver:Path,native_search:Path,session:r10.NativeSession|None=None):
    """Preserve R10 fallback exactly, then structural Pareto refinements."""
    t=time.perf_counter();own=session is None
    result={'schema':old.RESULT,'operation':old.OP,'source_sha256':old.file_sha(__file__),
            'input_sha256':request.get('input_sha256') if isinstance(request,dict) else None,
            'backend':'R11 proof memo + R10 exact fallback + signed structural factorization',
            'scope':'bounded host widths1..4 full signed operator; no hardware claim',
            'verified':False,'status':'refused','metrics':{},'exact_result':None,'proof':{}}
    try:
        if own:session=r10.NativeSession(native_search)
        assert session is not None
        if session.path!=Path(native_search).resolve():raise ValueError('native session identity')
        p,budget=old.parse(request);memo=Memo(p);before=session.stats()
        prior=old.run_operation(request,library=library,geo_driver=geo_driver)
        previous=old.Program.from_dict(prior['exact_result'])
        old_metric=memo.metrics(previous)
        if not prior['verified'] or old_metric!=prior['metrics']['selected']:raise ValueError('prior identity')
        memo.admit_prior(previous,prior['proof']['apedp_signed_unitary'])
        a,am,ar=search(previous,session,budget,0,memo)
        ap,ai=memo.certify(a)
        if a.digest!=previous.digest and not old.dominates(am,old_metric):raise ValueError('R9 resource mismatch')
        fallback,fm,fr=search(a,session,budget,1,memo)
        fp,fi=memo.certify(fallback)
        if fallback.digest!=a.digest and not old.dominates(fm,am):raise ValueError('R10 resource mismatch')
        fallback_wall=time.perf_counter()-t
        best,bm,rows=search(fallback,session,budget,2,memo)
        proof,exact=memo.certify(best)
        if best.digest!=fallback.digest and not old.dominates(bm,fm):raise ValueError('R11 resource mismatch')
        after=session.stats();delta={k:after[k]-before[k] for k in before}
        result.update(status='promoted' if best.digest!=fallback.digest else 'retained_r10',verified=True,exact_result=best.to_dict(),
                      metrics={'raw':memo.metrics(p),'r10_fallback':fm,'selected':bm,'fallback_wall_s':fallback_wall,
                               'total_wall_s':time.perf_counter()-t,'r9_inspections':len(ar),'r10_inspections':len(fr),
                               'r11_inspections':len(rows),'memo':memo.stats(),'native_cache':delta},
                      proof={'r10_fallback':fallback.to_dict(),'r10_signed_proof':fp,'r10_independent_exact':fi,
                             'apedp_signed_unitary':proof,'independent_exact':exact,'r11_routes':rows,
                             'structural_source_sha256':old.file_sha(structural.__file__),'r10_source_sha256':old.file_sha(r10.__file__),
                             'prior_sources':prior['proof']['sources'],'native_search_sha256':old.file_sha(native_search)})
    except (ValueError,ArithmeticError,TypeError,KeyError,AttributeError,OSError,TimeoutError,subprocess.SubprocessError,old.NativeRefusal,StopIteration) as exc:
        result.update(status='refused',verified=False,exact_result=None,metrics={},proof={'reason':str(exc)})
    finally:
        if own and session is not None:session.close()
    if result['verified']:result['metrics']['total_wall_s']=time.perf_counter()-t
    return result


def wide_independent(a,b):
    # Existing exact arithmetic oracle; the older public wrapper limits
    # nontrivial equality to four active wires. Explicitly extend bounded
    # full column enumeration to six, with no approximations.
    from axiom_loop.nexusq.developer_workspace import column
    if a.width!=b.width or not 1<=a.width<=6 or a.copies!=b.copies or len(a.gates)>64 or len(b.gates)>64:
        raise ValueError('wide audit domain')
    wires=tuple(range(a.width))
    for j in range(1<<a.width):
        if column(a.gates,wires,j)!=column(b.gates,wires,j):raise ValueError('wide signed operator mismatch')
    return {'method':'exact_Qsqrt2i_full_columns_explicit_width6','full_basis_columns':1<<a.width,'full_operator_equal':True}


def wide_structural(p,*,library:Path,geo_driver:Path,budget=24):
    """Separate wider transfer: strongest actual supported prior v8 routes,
    not an R10-wide incumbent (R10 native dictionary width<=4)."""
    if p.width not in (5,6) or len(p.gates)>64 or type(budget) is not int or not 1<=budget<=32:
        raise ValueError('wide transfer scope')
    # The archived GEO driver's global width bound is four. Transport its
    # supported local CX/SWAP blocks into their own coordinates instead.
    start=time.perf_counter();best=p;bm=old.metrics(p);seen={p.digest}
    raw=bm
    for _ in range(3):
        prior=best.digest
        o=old.dl.discover(old.POLICY,old.render_nq(best),library)
        candidates=[old.Program.from_dict(o["selected"])]
        candidates.extend(old.Program.from_dict(x["candidate"]) for x in o["history"] if x["proof"]["status"]=="CERTIFIED")
        candidates.extend(c for _,c in old.gtc_candidates(best))
        for i,j in old.blocks(best.gates,{"CX","SWAP"}):
            wires=sorted({q for _,*qs in best.gates[i:j] for q in qs})
            if len(wires)>4:continue
            mp={q:k for k,q in enumerate(wires)}
            local=old.Program("local",len(wires),tuple((op,*(mp[q] for q in qs)) for op,*qs in best.gates[i:j]))
            for _,c in old.geo_candidates(local,geo_driver):
                candidates.append(old.program(best,best.gates[:i]+tuple((op,*(wires[q] for q in qs)) for op,*qs in c.gates)+best.gates[j:]))
        for c in candidates:
            if c.digest in seen or len(c.gates)>64:continue
            seen.add(c.digest);m=old.metrics(c)
            if not old.dominates(m,raw):continue
            try:old.fullproof(p,c);wide_independent(p,c)
            except (ValueError,ArithmeticError):continue
            if old.vector(m)<old.vector(bm):best=c;bm=m
        if prior==best.digest:break
    wall=time.perf_counter()-start
    bp=old.fullproof(p,best);bi=wide_independent(p,best)
    base=best;metric=bm;seen={best.digest};count=0;records=[];t=time.perf_counter()
    while count<budget:
        improved=False
        for route,g in itertools.chain(structural.conjugate_candidates(best),structural.block_candidates(best)):
            if len(g)>64:continue
            c=old.program(best,g)
            if c.digest in seen:continue
            seen.add(c.digest);count+=1;m=old.metrics(c)
            if old.dominates(m,bm):
                proof=old.fullproof(p,c);ind=wide_independent(p,c)
                records.append({'route':route,'status':'promoted','metrics':m})
                best=c;bm=m;improved=True;break
            records.append({'route':route,'status':'resource_refused','metrics':m})
            if count>=budget:break
        if not improved:break
    return {'scope':'width5/6 transfer vs supported prior v8 routes; not full R10-width comparison',
            'raw':old.metrics(p),'prior':metric,'selected':bm,'prior_result':base.to_dict(),'selected_result':best.to_dict(),
            'prior_proof':bp,'prior_independent':bi,'proof':old.fullproof(p,best),'independent':wide_independent(p,best),
            'promoted':best.digest!=base.digest,'routes':records,'prior_wall_s':wall,'extra_wall_s':time.perf_counter()-t}
