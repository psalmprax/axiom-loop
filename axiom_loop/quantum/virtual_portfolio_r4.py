"""R4 exact probability-query compilation with monomial suffix, batched and reusable plans.

The suffix changes only output labels and phases, never basis probabilities.
Its removal is not a unitary rewrite or an amplitude-preserving transformation.
"""
from collections import Counter, OrderedDict
from time import perf_counter_ns
import json
from . import virtual_portfolio as old
from .model import digest


def rank(words):
    piv={}
    for x in words:
        while x:
            b=x.bit_length()-1
            if b in piv:x^=piv[b]
            else:piv[b]=x;break
    return len(piv)


def active_frame_shape(n,gates):
    """X-mask support-span bound in the inverse Clifford frame, no state simulation."""
    x=[1<<i for i in range(n)];z=[0]*n;magic=[]
    for op,*q in gates:
        if op=='CCX':
            c,d,t=q;x[t],z[t]=z[t],x[t];magic.append((z[c],z[d],z[t]));x[t],z[t]=z[t],x[t]
        elif op=='CCZ':magic.append(tuple(z[i] for i in q))
        elif op in ('T','TDG'):magic.append((z[q[0]],))
        elif op=='H':i=q[0];x[i],z[i]=z[i],x[i]
        elif op in ('S','SDG'):i=q[0];x[i]^=z[i]
        elif op=='CX':a,b=q;x[a]^=x[b];z[b]^=z[a]
        elif op=='CZ':a,b=q;x[a]^=z[b];x[b]^=z[a]
        elif op=='SWAP':a,b=q;x[a],x[b]=x[b],x[a];z[a],z[b]=z[b],z[a]
    # Each non-Clifford diagonal expansion toggles a subset of the recorded
    # X masks; free Clifford updates alter no stored basis label.
    # X-mask connected groups are only a routing proxy: Z-dependent phases
    # can correlate them, so group storage is not a certified memory bound.
    masks=[v for ms in magic for v in ms if v];r=rank(masks)
    groups=[]
    for m in masks:
        hit=[i for i,g in enumerate(groups) if m&g[0]];merged=(m,[m])
        for i in reversed(hit):
            w,a=groups.pop(i);merged=(merged[0]|w,merged[1]+a)
        groups.append(merged)
    sizes=[1<<rank(g[1]) for g in groups]
    return {'active_frame_rank_upper':r,'active_frame_support_upper':1<<r,
            'magic_group_count':len(groups),'magic_group_max_support_proxy':max(sizes,default=1),
            'magic_group_record_proxy':sum(sizes)+(n-sum(g[0].bit_count() for g in groups)),
            'nonclifford_count':len(magic)}


def structural_plan(n,gates,queries,p,f,d,*,resident=None):
    s=old.shape(n,gates);s.update(active_frame_shape(n,gates));g=len(gates)+1;q=max(1,len(queries));w=n+1
    # Relative integer work proxies, fixed before the new benchmark. Path
    # elimination may be far cheaper than this free-rank bound. Factorized
    # frame estimates count separate coefficient records before measurement.
    free=s['path_free_upper'];fs=s['active_frame_support_upper'];gs=s['magic_group_record_proxy'];mx=s['magic_group_max_support_proxy']
    path_states=1<<free if free<=32 else 1<<32
    compile_work={'path':g*w,'frame':g*(1+fs),'frame-factored':g*(1+gs),'dense':g*((1<<n)+7)//8}
    query_work={'path':q*w*w*path_states,'frame':q*w*(w+fs*fs),'frame-factored':q*w*(w+gs*mx),'dense':q*4}
    resident=resident or {}
    for r,obj in resident.items():
        compile_work[r]=0
        if r in ('frame','frame-factored'):
            actual=obj.obj.metrics();support=actual['active_support'];largest=actual.get('max_factor_support',support)
            query_work[r]=q*w*(w+support*largest)
    work={r:compile_work[r]+query_work[r] for r in compile_work}
    admitted={'path':free<=256 and path_states<=p,'frame':fs<=f,'frame-factored':mx<=f and gs<=f,'dense':n<=d}
    # Fixed Clifford path avoids quadratic branch-bound pessimism on pure
    # diagonal or rank-full path constraints; dense is always capped by width.
    routes=sorted((r for r in work if admitted[r]),key=lambda r:(work[r],r))
    routes += sorted((r for r in work if not admitted[r] and r!='dense'),key=lambda r:(work[r],r))
    return {'shape':s,'work_proxy':work,'compile_work_proxy':compile_work,'query_work_proxy':query_work,'resident_backends':list(resident),'estimated_admitted':admitted,'group_estimate_not_memory_bound':True,'routes':routes,'unique_queries':q,'verification_gate_count':len(gates)}


def strip_suffix(gates):
    k=len(gates)
    while k and gates[k-1][0]!='H':k-=1
    return gates[:k],gates[k:]


def inverse_suffix(index,suffix):
    for op,*q in reversed(suffix):
        if op in ('X','Y'):index^=1<<q[0]
        elif op in ('CX','CCX'):
            if all(index>>i&1 for i in q[:-1]):index^=1<<q[-1]
        elif op=='SWAP':
            a,b=q
            if (index>>a^index>>b)&1:index^=(1<<a)|(1<<b)
        elif op not in old.DIAGONAL:raise ValueError('not a monomial suffix gate')
    return index


def multiply(a,b):return old.canonical_prob(old.ringmul(a[0],b[0]),a[1]+b[1])


def power(a,k):
    r=((1,0,0,0),0)
    while k:
        if k&1:r=multiply(r,a)
        k>>=1
        if k:a=multiply(a,a)
    return r


class Backend:
    def __init__(self,r,n,g,p,f,d):
        self.route=r;self.budget=p;self.n=n
        if r=='path':
            from scientia_x.quantum_path_discovery import compile_circuit
            self.obj=compile_circuit(n,g,term_budget=50000,max_paths=4096)
            self.records=len(self.obj.phase)+n
        elif r in ('frame','frame-factored'):
            from axiom_gtc.exact_frame_simulator import ExactFrameSimulator,FactoredFrameSimulator
            cls=FactoredFrameSimulator if r=='frame-factored' else ExactFrameSimulator
            try:
                if r=='frame-factored':
                    from axiom_gtc.exact_factored_batch_readout import FactoredBatchFrameSimulator as cls
                else:
                    from axiom_gtc.exact_batch_readout import BatchFrameSimulator as cls
            except ImportError:pass
            self.obj=cls(n,max_support=min(f,1000000),max_steps=20000);self.obj.run(g)
            self.records=self.obj.support+2*n
        else:
            self.obj=old.dense_exact(n,g,limit=d);self.records=4*(1<<n)
    def query(self,labels):
        if self.route=='path':
            method=getattr(self.obj,'amplitudes',None)
            raw=method(labels,branch_budget=self.budget) if method else [self.obj.amplitude(i,branch_budget=self.budget) for i in labels]
            values=[old.amplitude_probability(a.numerator,a.hadamards) for a in raw]
        elif self.route in ('frame','frame-factored'):
            method=getattr(self.obj,'basis_probabilities',None)
            raw=method(labels) if method else [self.obj.basis_probability(i) for i in labels]
            values=[old.frame_probability(a) for a in raw]
        else:
            v,h=self.obj;values=[old.amplitude_probability(v[i],h) for i in labels]
        if len(values)!=len(labels) or not all(old.probability_in_unit_interval(x) for x in values):raise ArithmeticError('backend result contract')
        return values


class PreparedPortfolioR4:
    """Immutable admitted source, independent suffix proof, bounded reusable backend objects."""
    def __init__(self,n,circuit,*,path_branch_budget=100000,frame_support_cap=65536,dense_limit=12,max_cache_entries=65536,max_session_records=1<<20):
        from apedp_dyn.vqc_rewrite_verifier import verify_rewrite, verify_components
        from apedp_dyn.vqc_batch_verifier import verify_monomial_suffix
        self._verify_queries=verify_monomial_suffix
        p,f,d=path_branch_budget,frame_support_cap,dense_limit
        if any(type(x) is not int for x in (p,f,d,max_cache_entries,max_session_records)) or not(1<=p<=1<<20 and 1<=f<=1<<20 and 1<=d<=16 and 1<=max_cache_entries<=262144 and 1<=max_session_records<=1<<22):raise ValueError('execution budgets')
        self.n=n;self._g=tuple(old.validate(n,circuit));self._budget=p,f,d
        t=perf_counter_ns();r=old.rewrite(n,self._g,lookback=1);rc=verify_rewrite(r);prefix,suffix=strip_suffix(r['selected']);sc=verify_monomial_suffix(n,r['selected'],prefix,suffix,[],[])
        factors=old.components(n,prefix);fc=verify_components(n,prefix,factors)
        self._certificate=json.dumps({'rewrite':r,'rewrite_certificate':rc,'suffix_certificate':sc,'component_certificate':fc,'prefix':prefix,'suffix':suffix,'components':factors},sort_keys=True,separators=(',',':')).encode();self.certificate_id=__import__('hashlib').sha256(self._certificate).hexdigest();self._source=digest([n,self._g]);self._perm=tuple(r['output_permutation']);self._prefix=tuple(prefix);self._suffix=tuple(suffix);self._factors=tuple((tuple(x['wires']),tuple(x['gates'])) for x in factors)
        self._binding=digest([self._source,self._budget,self._perm,self._prefix,self._suffix,self._factors]);self._cache={};self._sessions=OrderedDict();self._max_entries=max_cache_entries;self._max_records=max_session_records
        self._immutable_refs=(self._g,self._budget,self._perm,self._prefix,self._suffix,self._factors,self._certificate);self._immutable_ids=(n,self._source,self._binding,self.certificate_id);self._batch_cache=OrderedDict();self.prepare_ns=perf_counter_ns()-t
    def certificate(self):return json.loads(self._certificate)
    def _check(self):
        # Immutable tuple/bytes references cannot be changed in place. Identity
        # detects replacement without serializing the entire source every query.
        if any(a is not b for a,b in zip(self._immutable_refs,(self._g,self._budget,self._perm,self._prefix,self._suffix,self._factors,self._certificate))) or self._immutable_ids!=(self.n,self._source,self._binding,self.certificate_id):raise ValueError('prepared plan binding')
    def _session(self,key,route):
        sk=(key,route);reused=sk in self._sessions
        if reused:obj=self._sessions.pop(sk)
        else:obj=Backend(route,*key,*self._budget)
        if obj.records<=self._max_records:
            while self._sessions and sum(x.records for x in self._sessions.values())+obj.records>self._max_records:self._sessions.popitem(last=False)
            self._sessions[sk]=obj
        return obj,reused
    def _cached(self,key,q):
        x,tag=self._cache[(key,q)]
        if tag!=digest([self._binding,key,q,x]) or old.canonical_prob(*x)!=x or not old.probability_in_unit_interval(x):raise ValueError('cached probability binding')
        return x
    def query(self,queries):
        p,f,d=self._budget;self._check()
        if not isinstance(queries,(list,tuple)) or not 1<=len(queries)<=4096 or any(type(x) is not int or not 0<=x<1<<self.n for x in queries):raise ValueError('basis query cap')
        batch=tuple(queries)
        if batch in self._batch_cache:
            values,qc_bytes,tag=self._batch_cache[batch]
            if digest([self._binding,batch,values,qc_bytes.hex()])!=tag:raise ValueError('cached batch binding')
            self._batch_cache.move_to_end(batch)
            return {'status':'EXACT','probabilities':list(values),'certificate_id':self.certificate_id,'source_id':self._source,'query_id':digest(queries),'suffix_query_certificate':json.loads(qc_bytes),'ledger':[],'metrics':{'repeated_query_batch':True,'exact_global_cache_hits':len(batch),'backend_compilations':0,'backend_session_reuses':0}}
        # Remap virtual SWAP output first, then reverse selected suffix.
        mapped=[old.remap_basis(x,self._perm) for x in queries];back=[inverse_suffix(x,self._suffix) for x in mapped]
        qc=self._verify_queries(self.n,self._prefix+self._suffix,self._prefix,self._suffix,mapped,back)
        groups={}
        for wires,g in self._factors:groups.setdefault((len(wires),g),[]).append(wires)
        probs=[((1,0,0,0),0)]*len(queries);ledger=[];hits=compiled=used=0
        for key,wires in groups.items():
            rows=[Counter(old.project_basis(x,w) for w in wires) for x in back]
            labels=sorted(set(q for row in rows for q in row))
            if len(labels)>4096:raise ValueError('local query cap')
            fresh=[q for q in labels if (key,q) not in self._cache];missing=set(fresh);lut={q:self._cached(key,q) for q in labels if q not in missing};hits+=len(lut);plan=None
            if fresh:
                resident={r:o for (k,r),o in self._sessions.items() if k==key};plan=structural_plan(*key,fresh,p,f,d,resident=resident)
                for r in plan['routes']:
                    try:
                        obj,reuse=self._session(key,r);compiled+=int(not reuse);used+=int(reuse)
                        vals=obj.query(fresh);lut.update(zip(fresh,vals));ledger.append({'route':r,'status':'EXACT','session_reused':reuse,'records':obj.records,'backend_metrics':obj.obj.metrics() if r in ('frame','frame-factored') else {},'queries':len(fresh),'plan':plan});break
                    except (ValueError,RuntimeError,ArithmeticError,ImportError) as e:ledger.append({'route':r,'status':'BOUNDED','reason':str(e),'plan':plan})
                else:return {'status':'BOUNDED_STOP','certificate_id':self.certificate_id,'ledger':ledger,'source_id':self._source}
                for q,v in zip(fresh,vals):
                    if len(self._cache)<self._max_entries:self._cache[(key,q)]=(v,digest([self._binding,key,q,v]))
            for i,row in enumerate(rows):
                for q,k in row.items():probs[i]=multiply(probs[i],power(lut[q],k))
        qc_bytes=json.dumps(qc,sort_keys=True,separators=(',',':')).encode();values=tuple(probs)
        if len(batch)<=self._max_entries:
            while self._batch_cache and (len(self._batch_cache)>=32 or sum(len(k) for k in self._batch_cache)+len(batch)>self._max_entries):self._batch_cache.popitem(last=False)
            self._batch_cache[batch]=(values,qc_bytes,digest([self._binding,batch,values,qc_bytes.hex()]))
        return {'status':'EXACT','probabilities':probs,'certificate_id':self.certificate_id,'source_id':self._source,'query_id':digest(queries),'suffix_query_certificate':qc,'ledger':ledger,'metrics':{'suffix_removed':len(self._suffix),'prefix_gates':len(self._prefix),'factors':len(self._factors),'unique_factor_structures':len(groups),'exact_cache_hits':hits,'backend_compilations':compiled,'backend_session_reuses':used,'resident_session_records':sum(x.records for x in self._sessions.values()),'prepare_ns':self.prepare_ns}}


def execute(spec,**budgets):
    if not isinstance(spec,dict) or set(spec)!={'n','circuit','queries'} or not isinstance(spec['queries'],dict) or set(spec['queries'])!={'basis_probabilities'}:raise ValueError('query schema')
    return PreparedPortfolioR4(spec['n'],spec['circuit'],**budgets).query(spec['queries']['basis_probabilities'])


def main(argv=None):
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);p.add_argument('--certificate',type=Path);p.add_argument('--path-branch-budget',type=int,default=100000);p.add_argument('--frame-support-cap',type=int,default=65536);p.add_argument('--dense-limit',type=int,default=12);a=p.parse_args(argv)
    s=json.loads(a.input.read_text());obj=PreparedPortfolioR4(s['n'],s['circuit'],path_branch_budget=a.path_branch_budget,frame_support_cap=a.frame_support_cap,dense_limit=a.dense_limit);r=obj.query(s['queries']['basis_probabilities']);r['ring_contract']='(a+b*zeta8+c*zeta8^2+d*zeta8^3)/2^exp, zeta8^4=-1'
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
    if a.certificate:a.certificate.write_bytes(obj._certificate)
    print(r['status']);return 0 if r['status']=='EXACT' else 2


if __name__=='__main__':raise SystemExit(main())
