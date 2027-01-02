"""Exact R10 host compiler: deterministic R9 fallback with cached search."""
from __future__ import annotations

import itertools
import os
import selectors
import subprocess
import time
from pathlib import Path

import compiler_backend as incumbent
import compiler_r9 as r9


class NativeSession:
    """Trusted subprocess; bounded protocol and per-width dictionary cache."""
    def __init__(self, path:Path):
        self.path=Path(path).resolve()
        self.process=subprocess.Popen([str(self.path)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,bufsize=0)
        self.sel=selectors.DefaultSelector()
        assert self.process.stdout is not None
        self.sel.register(self.process.stdout,selectors.EVENT_READ)
        self.buffer=b''
        self.queries=0;self.hits=0;self.builds=0;self.query_seconds=0.0
        self.closed=False

    def _line(self,deadline:float)->str:
        while b'\n' not in self.buffer:
            timeout=deadline-time.monotonic()
            if timeout<=0 or not self.sel.select(timeout):raise TimeoutError('native compiler timeout')
            assert self.process.stdout is not None
            b=os.read(self.process.stdout.fileno(),65536)
            if not b:raise ValueError('native compiler terminated')
            self.buffer+=b
            if len(self.buffer)>131072:raise ValueError('native compiler response budget')
        line,self.buffer=self.buffer.split(b'\n',1)
        if len(line)>200:raise ValueError('native compiler line budget')
        return line.decode('ascii')

    def proposals(self,p,budget:int,mode:int):
        if self.closed or not 1<=budget<=64 or mode not in (0,1):
            raise ValueError('native request')
        assert self.process.stdin is not None
        data=[f'{mode} {p.width} {len(p.gates)} {budget}']
        data+=[' '.join(map(str,g)) for g in p.gates]
        raw=('\n'.join(data)+'\n').encode('ascii')
        start=time.perf_counter();deadline=time.monotonic()+10
        try:
            self.process.stdin.write(raw);self.process.stdin.flush()
            count,hit,entries=map(int,self._line(deadline).split())
            if not 0<=count<=budget or hit not in (0,1) or not 1<=entries<=1_000_000:raise ValueError('native count')
            rows=[]
            for _ in range(count):
                i,j,n=map(int,self._line(deadline).split())
                if not 0<=i<j<=len(p.gates) or not 0<=n<=10:raise ValueError('native window')
                gates=[]
                for _ in range(n):
                    op,*q=self._line(deadline).split()
                    gates.append((op,*map(int,q)))
                rows.append(('rust-monomial-exact-window' if mode==0 else 'rust-r10-extended-exact-window',
                             incumbent.program(p,p.gates[:i]+tuple(gates)+p.gates[j:])))
            self.queries+=1;self.hits+=hit;self.builds+=1-hit
            self.query_seconds+=time.perf_counter()-start
            return rows
        except (ValueError,TypeError,OSError,TimeoutError,UnicodeError):
            self.close()
            raise

    def stats(self):
        return {'queries':self.queries,'hits':self.hits,'builds':self.builds,'query_s':self.query_seconds}

    def close(self):
        if self.closed:return
        self.closed=True
        try:
            if self.process.stdin is not None:
                self.process.stdin.write(b'quit\n');self.process.stdin.flush();self.process.stdin.close()
            self.process.wait(timeout=2)
        except (OSError,subprocess.TimeoutExpired):
            if self.process.poll() is None:self.process.kill();self.process.wait()
        finally:
            self.sel.close()
            if self.process.stdout is not None:self.process.stdout.close()

    def __enter__(self):return self
    def __exit__(self,*_):self.close()


def search(original,seed,session,budget,mode):
    """Mode 0 exactly follows the published R9 fallback search algorithm."""
    best=seed;bm=incumbent.metrics(seed);seen={best.digest};records=[]
    while len(records)<budget:
        updated=False
        if mode==0:
            routes=itertools.chain(r9.h_conjugation(best),r9.swap_conjugation(best),
                                  _lazy(session,best,min(64,budget-len(records)),0))
        else:
            routes=_lazy(session,best,min(64,budget-len(records)),1)
        for route,c in routes:
            if c.digest in seen:continue
            seen.add(c.digest)
            m=incumbent.metrics(c);row={'route':route,'candidate_digest':c.digest,'metrics':m,'status':'resource_refused'}
            if incumbent.dominates(m,bm):
                try:
                    independent=incumbent.exact_equivalence(original,c)
                    proof=incumbent.fullproof(original,c)
                    if not independent['full_operator_equal']:raise ValueError('signed operator mismatch')
                except (ValueError,ArithmeticError,incumbent.NativeRefusal) as exc:row.update(status='exact_refused',reason=str(exc))
                else:
                    row.update(status='promoted',proof_sha256=incumbent.sha(proof),independent_exact=independent)
                    best=c;bm=m;updated=True
            records.append(row)
            if updated or len(records)>=budget:break
        if not updated:break
    return best,bm,records


def _lazy(session,p,budget,mode):
    yield from session.proposals(p,budget,mode)


def optimize(request,*,library:Path,geo_driver:Path,native_search:Path,session:NativeSession|None=None):
    """Run actual prior portfolio, reproduce R9 exactly, then guarded R10.
    A reusable trusted session only caches nonsemantic dictionary construction,
    never proof decisions. Final proof replay is mandatory on every request.
    """
    own=session is None
    t=time.perf_counter()
    if own:session=NativeSession(native_search)
    result={'schema':incumbent.RESULT,'operation':incumbent.OP,'source_sha256':incumbent.file_sha(__file__),
            'input_sha256':request.get('input_sha256') if isinstance(request,dict) else None,
            'backend':'R10 cached native R9 exact fallback + bounded signed extended synthesis',
            'scope':'host finite exact full unitary width1..4; no hardware execution',
            'verified':False,'status':'refused','metrics':{},'exact_result':None,'proof':{}}
    try:
        assert session is not None
        if Path(native_search).resolve()!=session.path:raise ValueError('native session identity')
        before=session.stats()
        p,budget=incumbent.parse(request)
        s=time.perf_counter()
        old=incumbent.run_operation(request,library=library,geo_driver=geo_driver)
        previous=incumbent.Program.from_dict(old['exact_result'])
        old_metric=incumbent.metrics(previous)
        if not old['verified'] or old_metric!=old['metrics']['selected']:raise ValueError('prior proof mismatch')
        prior_wall=time.perf_counter()-s
        fallback,fm,fr=search(p,previous,session,budget,0)
        fp=incumbent.fullproof(p,fallback);fi=incumbent.exact_equivalence(p,fallback)
        if not fi['full_operator_equal'] or (fallback.digest!=previous.digest and not incumbent.dominates(fm,old_metric)):
            raise ValueError('R9 fallback proof/cost mismatch')
        fallback_wall=time.perf_counter()-t
        best,bm,rows=search(p,fallback,session,budget,1)
        if best.digest==fallback.digest:proof,exact=fp,fi
        else:
            proof=incumbent.fullproof(p,best);exact=incumbent.exact_equivalence(p,best)
            if not exact['full_operator_equal'] or not incumbent.dominates(bm,fm):raise ValueError('final exact resource gate')
        after=session.stats();delta={k:after[k]-before[k] for k in before}
        result.update(status='promoted' if best.digest!=fallback.digest else 'retained_r9',verified=True,exact_result=best.to_dict(),
                      metrics={'raw':incumbent.metrics(p),'prior_v8':old_metric,'r9_fallback':fm,'selected':bm,
                               'prior_wall_s':prior_wall,'fallback_wall_s':fallback_wall,'total_wall_s':time.perf_counter()-t,
                               'r9_inspections':len(fr),'r10_inspections':len(rows),'native_cache':delta},
                      proof={'r9_fallback':fallback.to_dict(),'r9_signed_proof':fp,'r9_independent_exact':fi,
                             'apedp_signed_unitary':proof,'independent_exact':exact,'r9_routes':fr,'r10_routes':rows,
                             'r9_source_sha256':incumbent.file_sha(r9.__file__),'prior_sources':old['proof']['sources'],
                             'native_search_sha256':incumbent.file_sha(native_search),'native_source_sha256':incumbent.file_sha(Path(__file__).with_name('monomial_r10.rs'))})
    except (ValueError,ArithmeticError,TypeError,KeyError,AttributeError,OSError,TimeoutError,subprocess.SubprocessError,incumbent.NativeRefusal,StopIteration) as exc:
        result.update(status='refused',verified=False,exact_result=None,metrics={},proof={'reason':str(exc)})
    finally:
        if own and session is not None:session.close()
    # Charge shutdown for standalone service.
    if result['verified']:result['metrics']['total_wall_s']=time.perf_counter()-t
    return result
