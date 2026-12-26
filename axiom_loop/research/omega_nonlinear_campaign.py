"""Proof-gated nonlinear circuit compiler; bounded global passes, reusable rules.
Unsupported operations (including measurements, rotations, condition boundaries)
are immutable barriers. No assumption of clean wires or particular input values.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import json,os,tempfile,time
from scientia_x import omega_nonlinear_discovery as sx
from axiom_gtc import omega_nonlinear_compiler as gtc
from apedp_dyn import omega_nonlinear_certificate as ap
from omega.omega_hypothesis_quotient import quotient_probe
from axiom_loop.quantum.model import Circuit,ARITY
from axiom_loop.quantum.verify import certify,evaluate

def cost(gs):return (sum(g[0] in ('CCX','CCZ') for g in gs),len(gs))

def normalize(gs):
    wires=tuple(sorted({q for g in gs for q in g[1:]}))
    if not wires:wires=(0,)
    ren={w:i for i,w in enumerate(wires)}
    return wires,tuple((op,*(ren[q] for q in qs)) for op,*qs in gs)

def remap(gs,wires):return tuple((op,*(wires[q] for q in qs)) for op,*qs in gs)
def exact(n,src,dst):
    c1=Circuit(tuple(range(n)),(),src);c2=Circuit(tuple(range(n)),(),dst)
    return certify(c1,c2,max_inputs=6)

@lru_cache(maxsize=3)
def graph_proof(n):
    d,_,edges=sx.distance_table(n);p=ap.check_distances(n,d)
    if p['edge_checks']!=edges:raise ValueError("graph accounting")
    return p

def propose(n,gs):
    c=Circuit(tuple(range(n)),(),gs)
    def obs(x):
        y,_,p=evaluate(c,x);return sum(v<<i for i,(_,v) in enumerate(y)),p
    claim=sx.conjecture(n,obs);routes=[('source',gs)]
    if n<=3:
        graph_proof(n);path=sx.shortest_path(claim['permutation'])
        old=tuple(g for g in gs if g[0] in gtc.VALUE)
        phase=gtc.phase_anf(claim['phase'],n)
        for tag,p in [('exact_permutation_phase',path),('original_path_phase',old)]:
            routes.append((tag,gtc.phase_path(n,p,phase)))
    aff=gtc.affine_product(claim,n)
    if aff is not None:routes.append(('affine_product',aff))
    shear=gtc.single_target(claim,n)
    if shear is not None:routes.append(('quadratic_shear',shear))
    # Try direct phase alone for identity maps, including affine-free oracles.
    if claim['permutation']==tuple(range(1<<n)):
        ph=gtc.direct_phase(claim['phase'],n)
        if ph is not None:routes.append(('direct_phase',ph))
    # MAG-GRAV experimental design chooses a discriminating observation
    # among the source and up to four generated hypotheses; independent
    # exhaustive certification still decides acceptance.
    ref=Circuit(tuple(range(n)),(),gs);distinct=[];seen=set()
    for tag,q in routes:
        q=tuple(q)
        if q not in seen:seen.add(q);distinct.append((tag,q))
    # Evaluate all bounded candidates via the separate symbolic/scalar interface.
    circuits=[Circuit(ref.wires,(),q) for _,q in distinct]
    predictions=[tuple(evaluate(c,x) for c in circuits) for x in range(1<<n)]
    probe=quotient_probe(predictions,[1]*len(predictions))
    best=gs;route='source';checks=0
    for tag,q in distinct[1:]:
        if not (cost(q)<cost(best) and len(q)<=4*len(gs)+16):continue
        if probe['probe'] is not None and predictions[probe['probe']][0]!=predictions[probe['probe']][distinct.index((tag,q))]:continue
        cert=exact(n,gs,q);checks+=cert.assignments
        if cert.status=='EXACT':best=q;route=tag
    return best,route,checks

class RuleBook:
    """Atomic single-writer catalogue; every imported rule re-certified."""
    def __init__(self,path=None):
        self.path=Path(path) if path else None;self.rules={};self.stats=Counter()
        if self.path and self.path.exists():
            doc=json.loads(self.path.read_text())
            if doc.get('schema')!=1:raise ValueError("rule schema")
            for n,a,b in doc['rules']:
                a,b=tuple(map(tuple,a)),tuple(map(tuple,b))
                if not 1<=n<=4 or cost(b)>=cost(a) or len(b)>4*len(a)+16 or exact(n,a,b).status!='EXACT':raise ValueError("invalid imported rule")
                self.rules[n,a]=b
    def save(self):
        if not self.path:return
        self.path.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(dir=self.path.parent)
        try:
            with os.fdopen(fd,'w') as f:json.dump({'schema':1,'rules':[[n,a,b] for (n,a),b in sorted(self.rules.items())]},f,separators=(',',':'));f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.path)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
    def refine(self,*,rounds=2,limit=256):
        """Recursively improve previously certified rules, not source code.
        Strict lexicographic descent, bounded work and direct original-to-new
        verification prevent circular trust and regression.
        """
        if not 0<=rounds<=8 or not 0<=limit<=10000:raise ValueError("refinement bounds")
        attempted=0;improved=0
        for _ in range(rounds):
            changed=0
            for (n,a),b in sorted(self.rules.items()):
                if attempted>=limit:return dict(attempted=attempted,improved=improved)
                attempted+=1
                if not b:continue
                c,_,checks=propose(n,b);self.stats['refinement_basis_checks']+=checks
                if cost(c)<cost(b) and len(c)<=4*len(a)+16:
                    cert=exact(n,a,c);self.stats['refinement_basis_checks']+=cert.assignments
                    if cert.status!='EXACT':raise RuntimeError("recursive rule failed")
                    self.rules[n,a]=c;changed+=1;improved+=1
            if not changed:break
        return dict(attempted=attempted,improved=improved)
    def discover(self,n,a):
        key=n,a
        if key in self.rules:self.stats['memory_hits']+=1;return self.rules[key]
        b,route,checks=propose(n,a);self.stats['candidate_basis_checks']+=checks
        self.stats['new_searches']+=1
        if b!=a:
            self.rules[key]=b;self.stats['rule_'+route]+=1
        return b

@lru_cache(maxsize=65536)
def commute_local(n,a,b):
    # Independent exhaustive pair proof (includes phase, arbitrary wire states).
    return exact(n,(a,b),(b,a)).status=='EXACT'

def commute(a,b):
    if not set(a[1:])&set(b[1:]):return True
    w,gs=normalize((a,b));return commute_local(len(w),*gs)

def canonical_gate(g):
    op,*q=g
    if op=='CCX':q=[*sorted(q[:2]),q[-1]]
    elif op in ('CZ','CCZ','SWAP'):q=sorted(q)
    return (op,*q)

def cancel_block(gs,stats,lookback=64):
    """Dependency-aware cancellation, across arbitrary width and disjoint gates.
    Every crossed gate exactly commutes; all supported gates are involutions.
    """
    out=[]
    for g in gs:
        g=canonical_gate(g)
        for i in range(len(out)-1,max(-1,len(out)-lookback-1),-1):
            h=out[i]
            if h==g:
                out.pop(i);stats['commuting_cancel_pairs']+=1
                stats['commuting_saved_costed']+=2*int(g[0] in ('CCX','CCZ'));break
            if not commute(h,g):out.append(g);break
        else:out.append(g)
    return tuple(out)

def segment(gs,book,stats,max_window=24,lookahead=4,budget=100000):
    """DP tiling of each entire barrier-delimited block. Candidate search
    bounded by support, window length, and novel normalized shape budget.
    """
    l=len(gs);dp=[None]*(l+1);dp[l]=(0,0);moves=[None]*l
    @lru_cache(maxsize=16384)
    def lookup(n,a):
        if (n,a) not in book.rules and book.stats['new_searches']>=budget:return a
        return book.discover(n,a)
    for i in range(l-1,-1,-1):
        a=gs[i];d=dp[i+1];best=(int(a[0] in ('CCX','CCZ'))+d[0],1+d[1]);move=(i+1,(a,))
        # Search only windows containing costed gates; no energy spent on
        # Clifford-only windows already addressed in R1.
        used=set();count=0;ends=[]
        for j in range(i,min(l,i+max_window)):
            used.update(gs[j][1:])
            if len(used)>4:break
            count+=int(gs[j][0] in ('CCX','CCZ'))
            if count and j>i:ends.append(j+1)
        if len(ends)>lookahead:ends=sorted(set(ends[:2]+ends[-(lookahead-2):]))
        for end in ends:
            src=gs[i:end];w,norm=normalize(src);cand=lookup(len(w),norm)
            if cand==norm:continue
            local=cost(cand);tail=dp[end];trial=(local[0]+tail[0],local[1]+tail[1])
            if trial<best:best=trial;move=(end,remap(cand,w))
        dp[i]=best;moves[i]=move
    out=[];i=0
    while i<l:
        j,g=moves[i]
        if j>i+1:stats['selected_windows']+=1
        out.extend(g);i=j
    return tuple(out)

def optimize_block(gs,book,stats,passes=3,budget=100000):
    for _ in range(passes):
        b=cancel_block(gs,stats)
        b=segment(b,book,stats,budget=budget)
        if cost(b)>=cost(gs):break
        if len(b)>4*len(gs)+16:raise RuntimeError("gate growth bound")
        gs=b;stats['improving_block_passes']+=1
    return gs

def parse(raw,width):
    t=raw.split()
    if not t or t[0].decode('ascii') not in ARITY:return None
    op=t[0].decode('ascii')
    if len(t)!=ARITY[op]+1 or any(not x.startswith(b'q') or not x[1:].isdigit() for x in t[1:]):return None
    q=tuple(int(x[1:]) for x in t[1:])
    if len(set(q))!=len(q) or any(x>=width for x in q):raise ValueError("bad wire")
    return (op,*q)

def compile_stream(source,destination,width,book,*,passes=3,budget=100000):
    if not 1<=width or not 1<=passes<=8 or budget<0:raise ValueError("bounds")
    source,destination=Path(source),Path(destination)
    if destination.exists() or source.resolve()==destination.resolve():raise ValueError("new output required")
    start=time.perf_counter();stats=Counter();block=[];old=sha256();new=sha256()
    fd,tmp=tempfile.mkstemp(dir=destination.parent)
    try:
        with os.fdopen(fd,'wb') as f,source.open('rb') as src:
            def emit(line):new.update(line);f.write(line)
            def flush():
                if not block:return
                s=cost(block);b=optimize_block(tuple(block),book,stats,passes,budget);c=cost(b)
                stats['blocks']+=1;stats['source_costed']+=s[0];stats['candidate_costed']+=c[0]
                stats['source_supported']+=s[1];stats['candidate_supported']+=c[1]
                for op,*q in b:emit((' '.join([op,*['q'+str(x) for x in q]])+'\n').encode())
                block.clear()
            for line in src:
                old.update(line);g=parse(line,width)
                if g is None:flush();stats['barriers']+=1;emit(line)
                else:block.append(g)
                # Bound resident block size; no transformation crosses this cut.
                if len(block)>=4096:flush()
            flush();f.flush();os.fsync(f.fileno())
        os.link(tmp,destination)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    book.save()
    return dict(source_sha256=old.hexdigest(),candidate_sha256=new.hexdigest(),width=width,stats=dict(stats),search=dict(book.stats),rules=len(book.rules),elapsed_seconds=time.perf_counter()-start,full_official_verification=False,scope="all supported barrier-delimited blocks; exact local equivalence; unchanged width")
