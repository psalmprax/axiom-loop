"""AXIOM-OMEGA bounded, proof-gated affine research campaign.

No network calls, self-modifying code, or unbounded search. All candidates are
verified by existing AXIOM-Q independent scalar semantics before selection.
"""
from hashlib import sha256
from pathlib import Path
from functools import lru_cache
import inspect,json,os,tempfile
from scientia_x import omega_affine_discovery as sx
from axiom_gtc import omega_affine_compiler as gtc
from apedp_dyn import omega_affine_certificate as ap
from omega import omega_probe_design as mag
from axiom_loop.quantum import model,verify


def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return sha256(canonical(x)).hexdigest()
def code_id():
    modules=(sx,gtc,ap,mag,model,verify)
    return digest([sha256(Path(inspect.getfile(m)).read_bytes()).hexdigest() for m in modules]+[sha256(Path(__file__).read_bytes()).hexdigest()])
def costs(c):
    return (len(c.wires),sum(g[0] in ('CCX','CCZ') for g in c.gates),sum(1 if g[0]=='CX' else 3 if g[0]=='SWAP' else 0 for g in c.gates),len(c.gates))
def observe(ref,x):
    y,s,p=verify.evaluate(ref,x)
    if any(v for _,v in s):raise ValueError('source scratch not restored')
    return sum(v<<i for i,(_,v) in enumerate(y)),p

def _reference_ok(ref):
    if not isinstance(ref,model.Circuit) or not 1<=len(ref.logical)<=4 or len(ref.wires)>12 or len(ref.gates)>10000:raise ValueError('bounded research domain')
    if verify.certify(ref,ref,max_inputs=4).status!='EXACT':raise ValueError('invalid clean source contract')

@lru_cache(maxsize=4)
def design_probe(n):
    # Distinguish the affine hypothesis from sparse single-quadratic phase
    # defects which are indistinguishable on zero and basis probes.
    mons=[(1<<i)|(1<<j) for i in range(n) for j in range(i+1,n)]
    inputs=tuple(range(1<<n));pred=[tuple([0]+[int(x&m==m) for m in mons]) for x in inputs]
    result=mag.choose_probe(pred,[1]*len(inputs),range(1+len(mons)))
    probe=result['probe']
    return dict(result,probe_input=inputs[probe] if probe is not None else None,hypotheses=1+len(mons))

class Journal:
    """Single-writer atomic journal. On restart semantic replay is mandatory.

    Hash chain detects incidental corruption, not malicious authenticated edits.
    A read validates every accepted circuit again and the recorded certificates.
    """
    def __init__(self,path):
        self.path=Path(path);self.code=code_id();self.events=[]
        if self.path.exists():
            doc=json.loads(self.path.read_text())
            if doc.get('code')!=self.code or doc.get('schema')!=1:raise ValueError('journal code/schema mismatch')
            prior='0'*64
            for e in doc['events']:
                if e['previous']!=prior or digest({k:v for k,v in e.items() if k!='hash'})!=e['hash']:raise ValueError('journal hash mismatch')
                ref=model.Circuit.from_data(e['reference']);_reference_ok(ref)
                claim=sx.conjecture(len(ref.logical),lambda x:observe(ref,x))
                if digest(claim)!=digest(e['claim']):raise ValueError('journal claim differs')
                proof=ap.falsify_affine(len(ref.logical),claim,lambda x:observe(ref,x),probes=e['probes'])
                if digest(proof)!=digest(e['claim_verdict']):raise ValueError('journal claim verdict differs')
                cand=model.Circuit.from_data(e['selected'])
                if verify.certify(ref,cand,max_inputs=4).status!='EXACT' or any(a>b for a,b in zip(costs(cand),costs(ref))):raise ValueError('journal failed semantic replay')
                if e.get('path') is not None:
                    if proof['status']!='EXACT_AFFINE_MODEL':raise ValueError('invalid transferred path')
                    replay=model.Circuit(ref.logical,(),gtc.compile_affine(claim,e['path'],ref.logical))
                    if verify.certify(ref,replay,max_inputs=4).status!='EXACT':raise ValueError('journal path invalid')
                prior=e['hash'];self.events.append(e)
    def append(self,event):
        prior=self.events[-1]['hash'] if self.events else '0'*64
        e=dict(event,previous=prior);e['hash']=digest(e);events=[*self.events,e]
        self.path.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(prefix=self.path.name+'.',dir=self.path.parent)
        try:
            with os.fdopen(fd,'wb') as f:f.write(canonical({'schema':1,'code':self.code,'events':events}));f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.path)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        self.events=events
    def transfer(self,rows):
        candidates=[tuple(tuple(z) for z in e['path']) for e in self.events if e.get('path') is not None and tuple(e['claim']['rows'])==tuple(rows)]
        return min(candidates,key=lambda x:(len(x),x),default=None)

class Campaign:
    """Finite costed portfolio with exact proof budget, reuse, and source fallback."""
    def __init__(self,*,edge_budget=500000,policy='adaptive',journal=None):
        if type(edge_budget) is not int or edge_budget<0 or policy not in ('adaptive','gaussian'):raise ValueError('invalid research budget')
        self.remaining=edge_budget;self.policy=policy;self.journal=journal;self.graphs={};self.edge_work=0
    def _graph(self,n):
        if n in self.graphs:return self.graphs[n]
        states=1
        for k in range(n):states*=2**n-2**k
        reserve=2*states*n*(n-1)
        if reserve>self.remaining:return None
        self.remaining-=reserve;self.edge_work+=reserve
        table,edges=sx.distance_table(n);proof=ap.prove_distances(n,table)
        if edges+proof['edge_checks']!=reserve:raise RuntimeError('work accounting mismatch')
        self.graphs[n]=proof;return proof
    def run(self,ref):
        _reference_ok(ref);n=len(ref.logical);oracle=lambda x:observe(ref,x)
        claim=sx.conjecture(n,oracle);design=design_probe(n);probes=[] if design['probe_input'] is None else [design['probe_input']]
        verdict=ap.falsify_affine(n,claim,oracle,probes=probes)
        candidates=[];best=ref;chosen='source';saved_path=None;path_best=None;graph=None
        if verdict['status']=='EXACT_AFFINE_MODEL':
            baseline=gtc.gaussian(claim['rows']);routes=[('gaussian',baseline)]
            transfer=self.journal.transfer(claim['rows']) if self.journal is not None else None
            if transfer is not None and self.policy=='adaptive':routes.append(('memory',transfer))
            # Number of changed rows is a rigorous CNOT-count lower bound.
            lower=sum(r!=1<<i for i,r in enumerate(claim['rows']))
            if self.policy=='adaptive' and len(baseline)>lower:
                graph=self._graph(n)
                if graph is not None:routes.append(('exact_graph',sx.shortest_path(claim['rows'])))
            seen=set()
            for name,path in routes:
                path=tuple(path)
                if path in seen:continue
                seen.add(path);candidate=model.Circuit(ref.logical,(),gtc.compile_affine(claim,path,ref.logical))
                cert=verify.certify(ref,candidate,max_inputs=4);exact=cert.status=='EXACT'
                candidates.append({'route':name,'cost':costs(candidate),'certificate':cert.data(),'path_length':len(path)})
                if not exact:continue
                if path_best is None or (len(path),path)<(len(path_best),path_best):path_best=path
                if all(a<=b for a,b in zip(costs(candidate),costs(ref))) and costs(candidate)<costs(best):best=candidate;chosen=name;saved_path=path
        result={'reference':ref.data(),'claim':claim,'claim_verdict':verdict,'experiment_design':design,'probes':probes,'selected':best.data(),'route':chosen,'source_cost':costs(ref),'selected_cost':costs(best),'path':path_best,'candidates':candidates,'graph':graph,'remaining_edges':self.remaining,'external_competition_verified':False}
        if self.journal is not None:self.journal.append(result)
        return result
