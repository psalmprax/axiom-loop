"""SCIENTIA-X recurrence discovery and exact admission for qOS phase chains."""
from pathlib import Path
import hashlib, importlib.util, json, random, sys, time
from functools import lru_cache
from types import MappingProxyType

ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'qos-nexus/repos/non-neural-program-search/src/scientia_x/linear_discovery.py'
SOURCE_SHA='71927799afa9b2623f89253f617f98b6832239b02ae3bded146221f14e82d638'
PROBLEM_ID='dea7b8386f11fca637b6f82559c279273157a7432e8396e21fb9b89d354c68c8'
PHASE=ROOT/'qos-r2/phase/10m-chart.json'
PHASE_SHA='79b5dbff5e1c72234fc7a7d1c6a5c88c1a728e421b13532191a453ad3c9ec336'
PIN='e7ea2c7980ba1a5fe3870c3f57b2158ebc36cab7'
BASE=ROOT/'qos-r2/oslayer/compact_transfer.py'
BASE_SHA='ec4f350e51de80eb075d7263de677f3aecac905184bf15a70d8d370e81cb0242'
PARENT=ROOT/'qos-r3/structured/demo-output/phase10000000.json'
PARENT_SHA='19eaa005f43e2b3ced08fc8a7505c5de45ef9acb895d15a1f63870d5a83f3159'
NATIVE=ROOT/'qos100k/stream10m/receipt-10m.json'
NATIVE_SHA='2c9a33d076fabb0f7179df052c49b1881df57fc44b8177197af62d9865986eaa'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def load(path,name,expected):
    if sha(path)!=expected:raise ValueError(f'changed source: {name}')
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s)
    s.loader.exec_module(m);return m
def mul(A,B):
    a,b,c,d=A;e,f,g,h=B
    return (a*e+b*g,a*f+b*h,c*e+d*g,c*f+d*h)
def norm(A):
    if not any(A):return A,0
    e=min((abs(x)&-abs(x)).bit_length()-1 for x in A if x)
    return tuple(x>>e for x in A),e
@lru_cache(maxsize=256)
def local(cubic,x,z):
    # Independent phase-difference truth table; endpoint index (a,d).
    def phase(t):
        a,b,c,d=[(t>>i)&1 for i in range(4)]
        return (a*b+b*c+c*d+cubic*a*b*(c+d))%2
    acc=[0]*4
    for v in range(16):
        parity=(phase(v)+phase(v^x)+(v&z).bit_count())%2
        acc[2*(v&1)+(v>>3)]+=1-2*parity
    return norm(tuple(acc))
def signed(v,p):return v if v<=p//2 else v-p
def discover_one(cubic,x,z,proposer):
    A,e=local(cubic,x,z)
    powers=[A]
    for _ in range(11):powers.append(mul(powers[-1],A))
    p=proposer.MODULUS
    models=[proposer.discover([v[j]%p for v in powers[:8]]) for j in range(4)]
    if not any(A):
        if any(m['lag'] for m in models):raise ValueError('zero chart nonzero recurrence')
        lam=0
    else:
        active=[m['lag'] for m,a in zip(models,A) if a]
        if any(len(m)!=1 for m in active) or len({tuple(m) for m in active})!=1:raise ValueError('no scalar recurrence')
        lam=-signed(active[0][0],p)
    if any((powers[i][j]-lam*powers[i-1][j]) for i in range(8,12) for j in range(4)):
        raise ValueError('fresh exact holdout failed')
    return {'cubic':cubic,'x':x,'z':z,'matrix':list(A),'dyadic_shift':e,'lambda':lam,
            'proposer_lags':[m['lag'] for m in models],'finite_field':p,'train_steps':8,'heldout_steps':4}
def verify_one(record):
    c,x,z=(record[k] for k in ('cubic','x','z'))
    if type(c)!=int or c not in (0,1) or type(x)!=int or x not in range(16) or type(z)!=int or z not in range(8):raise ValueError('chart key')
    A,e=local(c,x,z);lam=record['lambda']
    if (type(lam)!=int or type(record['dyadic_shift'])!=int or list(A)!=record['matrix'] or e!=record['dyadic_shift']
        or abs(lam) not in (0,1,2,4,8) or mul(A,A)!=tuple(lam*v for v in A)):raise ValueError('integer recurrence certificate')
    if not any(A) and lam!=0:raise ValueError('zero canonical recurrence')
    return A,e,lam
def discover():
    proposer=load(SRC,'scx_linear_discovery',SOURCE_SHA)
    return [discover_one(c,x,z,proposer) for c in range(2) for x in range(16) for z in range(8)]
def validate_table(table):
    if len(table)!=256:raise ValueError('incomplete partitions')
    idx={}
    for rec in table:
        key=tuple(rec[k] for k in ('cubic','x','z'))
        if key in idx:raise ValueError('duplicate partition')
        idx[key]=verify_one(rec)
    return MappingProxyType(idx)
class CheckedOnUse:
    """Bind the complete chart key partition, certify exactly each used recurrence.
    No unvisited coefficient is claimed checked in this invocation."""
    def __init__(self,records):
        self.raw={}
        self.checked={}
        for rec in records:
            key=tuple(rec[k] for k in ('cubic','x','z'))
            if key in self.raw or any(type(v)!=int for v in key) or key[0] not in range(2) or key[1] not in range(16) or key[2] not in range(8):
                raise ValueError('invalid/duplicate chart key')
            self.raw[key]=rec
        if len(self.raw)!=256:raise ValueError('incomplete chart partition')
    def __contains__(self,key):return key in self.raw
    def __getitem__(self,key):
        if key not in self.checked:self.checked[key]=verify_one(self.raw[key])
        return self.checked[key]
def masks(q,j,n,k):
    # Independent direct transcription of frozen observable ABI.
    x=int(q in (3,7) or q in (0,6) and j==0 or q in (1,8) and j==n-2 or q==2 and j%3==1 or q==5 and j in (0,1))
    z=int(q==4 or q==5 and j in (0,1) or q==6 and j==0 or q==8 and j in (n-3,n-1))
    if q==7:z=int(j in (0,n-1))^int(j<3*k and j%3==2)^int(0<j<=3*k and j%3==0)
    return x,z
def pattern(q,i,n,k):
    offset=3*i;bits=[masks(q,offset+j,n,k) for j in range(4)]
    return int(i<k),sum(x<<j for j,(x,z) in enumerate(bits)),sum(z<<j for j,(x,z) in enumerate(bits[:3]))
def execute(req,table):
    if type(req)!=dict or set(req)!= {'version','qubits','cubic_tiles'} or req['version']!='qos.stream.phasechain.v1':raise ValueError('typed descriptor required')
    n,k=req['qubits'],req['cubic_tiles']
    if type(n)!=int or type(k)!=int or not 4<=n<=10000000 or (n-1)%3 or not 1<=k<=(n-1)//3:raise ValueError('descriptor bounds')
    m=(n-1)//3;cuts=sorted({0,min(1,m),k,min(k+1,m),max(0,m-1),m})
    out=[];units=0;runs=0;skips=0
    for q in range(9):
        vec=(1,1);exp=0;overlap=0
        for a,b in zip(cuts,cuts[1:]):
            p=pattern(q,a,n,k);length=b-a
            # Partition transitions proven by explicit first/last and cubic boundary predicates.
            if p!=pattern(q,b-1,n,k):raise ValueError('nonconstant mask')
            if p not in table:raise ValueError('missing checked recurrence')
            A,e,lam=table[p];runs+=1
            overlap+=length*(p[1]&p[2]).bit_count();exp+=length*e
            if not any(vec) or not any(A) or (lam==0 and length>1):
                vec=(0,0);skips+=1;continue
            s=length-1
            if s and lam:
                power=abs(lam).bit_length()-1
                if abs(lam)!=1<<power:raise ValueError('nondyadic scalar')
                exp+=s*power
                if lam<0 and s%2:vec=tuple(-v for v in vec)
            u,v=vec
            vec,shift=norm((u*A[0]+v*A[2],u*A[1]+v*A[3]));exp+=shift;units+=1
        tx,tz=masks(q,n-1,n,k);overlap+=tx*tz
        s=vec[0]+(-vec[1] if tz else vec[1])
        if not s:mean=(0,0)
        else:
            if overlap%2:raise ValueError('odd-Y nonzero')
            if overlap%4==2:s=-s
            magnitude=abs(s);e=magnitude.bit_length()-1
            if magnitude!=1<<e or n-exp-e<0:raise ValueError('unexpected nondyadic mean')
            mean=(1 if s>0 else -1,n-exp-e)
        out.append({'query':q,'numerator':mean[0],'denominator_exponent':mean[1]})
    return {'observables':out,'vector_matrix_products':units,'run_count':runs,'zero_run_skips':skips,'matrix_matrix_products':0}
def run():
    sys.path.insert(0,str(ROOT));base=load(BASE,'r2_compact',BASE_SHA)
    campaign=json.loads((ROOT/'qos-nexus/campaign.json').read_text())
    if campaign.get('problem_id')!=PROBLEM_ID or campaign['problem']['inputs']['workloads']['phase']['baseline_source']!=PHASE_SHA:raise ValueError('campaign mismatch')
    if sha(PARENT)!=PARENT_SHA or sha(NATIVE)!=NATIVE_SHA or sha(PHASE)!=PHASE_SHA:raise ValueError('parent source changed')
    start=time.perf_counter_ns();records=discover();search_ns=time.perf_counter_ns()-start
    start=time.perf_counter_ns();idx=validate_table(records);certificate_ns=time.perf_counter_ns()-start
    controls=0
    for rec in records:
        corrupt=dict(rec);corrupt['lambda']+=1
        try:verify_one(corrupt)
        except ValueError:controls+=1
        else:raise ValueError('tamper accepted')
    panel=[(m,k) for m in range(1,33) for k in range(1,m+1)]
    rng=random.Random(519926)
    panel += [(m,k) for m in (33333,3333333) for k in (1,2,m//2,m-1,m)]
    panel += [(m,rng.randint(1,m)) for m in [rng.randint(33,3333333) for _ in range(200)]]
    # Frozen parent descriptor.
    real={'version':'qos.stream.phasechain.v1','qubits':10000000,'cubic_tiles':50000}
    for m,k in panel:
        req=dict(version=real['version'],qubits=3*m+1,cubic_tiles=k)
        assert base.analytic_means(req)['observables']==execute(req,idx)['observables']
    ref=base.analytic_means(real);cand=execute(real,idx)
    lazy=CheckedOnUse(records);assert execute(real,lazy)==cand
    assert ref['observables']==cand['observables']
    native=json.loads(NATIVE.read_text())
    assert cand['observables']==[{k:r[k] for k in ('query','numerator','denominator_exponent')} for r in native['observables']]
    import statistics
    timings={'baseline':[],'candidate':[],'candidate_recertified':[],'candidate_used_recertified':[]}
    for i in range(40):
        names=('baseline','candidate','candidate_recertified','candidate_used_recertified')
        for name in (names if i%2==0 else names[::-1]):
            base._block_matrix.cache_clear();local.cache_clear()
            st=time.perf_counter_ns()
            if name=='baseline':res=base.analytic_means(real)
            elif name=='candidate':res=execute(real,idx)
            elif name=='candidate_recertified':res=execute(real,validate_table(records))
            else:res=execute(real,CheckedOnUse(records))
            timings[name].append(time.perf_counter_ns()-st)
            assert res['observables']==ref['observables']
    proof={'schema':'scientia-x.qos.phase.recurrence.v1','problem_id':PROBLEM_ID,'parent_sha256':PHASE_SHA,'records':records}
    result={'passed':True,'scope':'exact analytical nine ideal Pauli means; no native gate, decoder or shot changes','source_commit':PIN,'problem_id':PROBLEM_ID,'phase_parent_sha256':PHASE_SHA,
      'source_sha256':SOURCE_SHA,'parent_sha256':PARENT_SHA,'baseline_sha256':BASE_SHA,'native_receipt_sha256':NATIVE_SHA,
      'candidate_sha256':digest(proof),'request':real,'request_sha256':digest(real),'baseline':ref,'candidate':cand,
      'discovery_charts':len(records),'actual_scalar_search_calls':len(records)*4,'train_scalar_observations':len(records)*4*8,
      'exact_holdout_scalar_values':len(records)*4*4,'tamper_refusals':controls,'fresh_descriptor_comparisons':len(panel),
      'analytical_valid_descriptor_count':3333333*3333334//2,'analytical_scope':'all accepted compact (3m+1,k), 1<=k<=m<=3333333; complete local mask charts and exact run partition, not individually executed',
      'search_wall_ns':search_ns,'certificate_wall_ns':certificate_ns,'timings_ns':timings,
      'median_ns':{k:int(statistics.median(v)) for k,v in timings.items()},
      'used_chart_certificates':len(lazy.checked),'native_samples_new':0,'gate_count_change':0}
    out=Path(__file__).parent/'results';out.mkdir(exist_ok=True)
    (out/'certificate.json').write_bytes(canonical(proof)+b'\n')
    (out/'receipt.json').write_bytes(canonical(result)+b'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('timings_ns','baseline','candidate')},indent=2))
    print(cand)
    return result
if __name__=='__main__':run()
