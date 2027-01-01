"""Separate APEDP-proposed coalescing challenger of SCIENTIA-X R1."""
from phase_recurrence import *
import statistics
FIRST=Path(__file__).parent/'results/receipt.json'
FIRST_SHA='6996e2bacf4fbceec1abbf1915d688ed91ddfbfbd8eb5eef0624bc1b2d1522a0'
CERT=Path(__file__).parent/'results/certificate.json'
CERT_SHA='81d29b08866b4414456d9580dbc8e7de0bc56549ae2964391d7c7d78955f55ba'

def runs(q,n,k):
    m=(n-1)//3;cuts=sorted({0,min(1,m),k,min(k+1,m),max(0,m-1),m})
    out=[]
    for a,b in zip(cuts,cuts[1:]):
        p=pattern(q,a,n,k)
        if p!=pattern(q,b-1,n,k):raise ValueError('bad boundary')
        if out and out[-1][2]==p:
            st,stop,key=out[-1]
            if stop!=a:raise ValueError('nonconsecutive')
            out[-1]=(st,b,key)
        else:out.append((a,b,p))
    if sum(b-a for a,b,p in out)!=m:raise ValueError('coverage')
    return out

def coalesced(req,table):
    if type(req)!=dict or set(req)!= {'version','qubits','cubic_tiles'} or req['version']!='qos.stream.phasechain.v1':raise ValueError('typed descriptor required')
    n,k=req['qubits'],req['cubic_tiles']
    if type(n)!=int or type(k)!=int or not 4<=n<=10000000 or (n-1)%3 or not 1<=k<=(n-1)//3:raise ValueError('descriptor bounds')
    out=[];units=0;skips=0;nruns=0
    for q in range(9):
        vec=(1,1);exp=0;overlap=0
        for a,b,p in runs(q,n,k):
            length=b-a;A,e,lam=table[p];nruns+=1
            overlap+=length*(p[1]&p[2]).bit_count();exp+=length*e
            if not any(vec) or not any(A) or (lam==0 and length>1):
                vec=(0,0);skips+=1;continue
            r=length-1
            if r and lam:
                power=abs(lam).bit_length()-1
                if abs(lam)!=1<<power:raise ValueError('nondyadic scalar')
                exp+=r*power
                if lam<0 and r%2:vec=(-vec[0],-vec[1])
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
    return {'observables':out,'vector_matrix_products':units,'run_count':nruns,'zero_run_skips':skips,'matrix_matrix_products':0}

def study():
    if sha(FIRST)!=FIRST_SHA or sha(CERT)!=CERT_SHA or sha(PHASE)!=PHASE_SHA or sha(BASE)!=BASE_SHA:raise ValueError('source changed')
    parent=json.loads(FIRST.read_text());cert=json.loads(CERT.read_text());records=cert['records'];table=validate_table(records)
    sys.path.insert(0,str(ROOT));base=load(BASE,'r2_compact',BASE_SHA);req=parent['request']
    rng=random.Random(631028)
    # Independent fresh seed and all descriptor combinations of a new range.
    panel=[(m,k) for m in range(33,50) for k in range(1,m+1)]
    panel += [(m,rng.randint(1,m)) for m in [rng.randint(50,3333333) for _ in range(300)]]
    panel += [(m,k) for m in (1,2,33333,3333333) for k in sorted({1,m,max(1,m-1)})]
    for m,k in panel:
        r=dict(version=req['version'],qubits=3*m+1,cubic_tiles=k)
        old=execute(r,table);out=coalesced(r,table)
        assert old['observables']==out['observables']==base.analytic_means(r)['observables']
        assert old['run_count']>=out['run_count'] and old['vector_matrix_products']>=out['vector_matrix_products']
        for q in range(9):
            rr=runs(q,r['qubits'],k)
            assert all(x[2]!=y[2] for x,y in zip(rr,rr[1:]))
    first=execute(req,table);candidate=coalesced(req,table)
    assert first['observables']==candidate['observables']==parent['candidate']['observables']
    timings={k:[] for k in ('r2','first_cached','coalesced_cached','first_used_recertified','coalesced_used_recertified')}
    for i in range(60):
        keys=list(timings)
        for key in (keys if i%2==0 else keys[::-1]):
            base._block_matrix.cache_clear();local.cache_clear();st=time.perf_counter_ns()
            if key=='r2':result=base.analytic_means(req)
            elif key=='first_cached':result=execute(req,table)
            elif key=='coalesced_cached':result=coalesced(req,table)
            elif key=='first_used_recertified':result=execute(req,CheckedOnUse(records))
            else:result=coalesced(req,CheckedOnUse(records))
            timings[key].append(time.perf_counter_ns()-st)
            assert result['observables']==candidate['observables']
    artifact={'schema':'scientia-x.qos.phase.coalesced.v1','problem_id':PROBLEM_ID,'parent_sha256':FIRST_SHA,'certificate_sha256':CERT_SHA,'request':req,'partitions':[{'query':q,'runs':[list(x) for x in runs(q,req['qubits'],req['cubic_tiles'])]} for q in range(9)]}
    receipt={'passed':True,'scope':'exact analytical nine ideal Pauli means, no native samples or gate changes','problem_id':PROBLEM_ID,'source_commit':PIN,'parent_sha256':FIRST_SHA,'certificate_sha256':CERT_SHA,'artifact_sha256':digest(artifact),'candidate':candidate,'previous':first,'fresh_descriptor_comparisons':len(panel),'timings_ns':timings,'median_ns':{k:int(statistics.median(v)) for k,v in timings.items()},'native_samples_new':0,'gate_count_change':0}
    p=Path(__file__).parent/'results'
    (p/'coalesced-artifact.json').write_bytes(canonical(artifact)+b'\n')
    (p/'coalesced-receipt.json').write_bytes(canonical(receipt)+b'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k!='timings_ns'},indent=2))
if __name__=='__main__':study()
