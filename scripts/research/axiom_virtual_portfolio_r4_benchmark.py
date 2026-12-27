"""Frozen structural R4 holdout: no fitting, no timing-based route selection."""
import random,time,json,statistics,hashlib,argparse
from pathlib import Path
from axiom_loop.quantum import virtual_portfolio as r3,virtual_portfolio_r4 as r4
from apedp_dyn.vqc_batch_verifier import verify_monomial_suffix
SEED=93704637

def cases():
    rng=random.Random(SEED)
    for n in (4,6,8,10,12):
        for variant in range(2):
            g=[]
            for i in range(8*n):
                op=rng.choice(list(r3.ARITY));g.append((op,*rng.sample(range(n),r3.ARITY[op])))
            q=rng.sample(range(1<<n),min(16,1<<n));a=q[:len(q)//2];b=q[len(q)//2:]
            yield f'mixed-{n}-{variant}',n,g,a,b,{},None
    for n in (64,128):
        # H T H product with different local phases, terminal affine tail.
        prefix=[gate for i in range(n) for gate in [('H',i),('T' if i%2 else 'TDG',i),('H',i)]];tail=[('CX',i,i+1) for i in range(n-1)]+[('X',i) for i in range(0,n,7)]
        a=[rng.getrandbits(n) for _ in range(4)];b=[rng.getrandbits(n) for _ in range(4)];yield f'connected-magic-affine-{n}',n,prefix+tail,a,b,{},(prefix,tail)
        # Terminal Toffoli network is classically reversible. Width remains
        # physically connected, but final output probabilities are relabeled.
        tail=[('CCX',i,i+1,i+2) for i in range(n-2)]+[('Y',i) for i in range(0,n,9)]+[('CCZ',i,i+1,i+2) for i in range(0,n-2,3)]
        yield f'connected-magic-nonlinear-{n}',n,prefix+tail,a,b,{'path_branch_budget':256,'frame_support_cap':256},(prefix,tail)
    for n in (16,20,64,128):
        g=[]
        for layer in range(6):
            g += [('H',i) for i in range(n)]+[('CX',i,(i+1)%n) for i in range(layer%2,n,2)]+[('S',i) for i in range(layer%3,n,3)]
            if n<=20:g += [('T',rng.randrange(n))]
        a=[0]+[rng.getrandbits(n) for _ in range(3)];b=[rng.getrandbits(n) for _ in range(4)]
        yield f'connected-deep-{n}',n,g,a,b,{},None
    n=24;g=[]
    for layer in range(14):g += [('H',i) for i in range(n)]+[('T',i) for i in range(n)]+[('CX',i,i+1) for i in range(layer%2,n-1,2)]
    yield 'hard-nonlinear-24',n,g,[1,0],[2,3],{'path_branch_budget':1,'frame_support_cap':4,'dense_limit':12},None

def analytic(n,prefix,tail,q):
    # Separate direct classical inverse replay and product of identical
    # one-qubit probability factors. No LOOP query transporter used.
    out=[];mapped=[]
    for x in q:
        v=[(x>>i)&1 for i in range(n)]
        for gate in tail[::-1]:
            op,*w=gate
            if op in ('X','Y'):v[w[0]]^=1
            elif op=='CX':v[w[1]]^=v[w[0]]
            elif op=='CCX':v[w[2]]^=v[w[0]]&v[w[1]]
        mapped.append(sum(bit<<i for i,bit in enumerate(v)))
        p=((1,0,0,0),0)
        for bit in v:p=r3.canonical_prob(r3.ringmul(p[0],(2,-1,0,1) if bit else (2,1,0,-1)),p[1]+2)
        out.append(p)
    verify_monomial_suffix(n,prefix+tail,prefix,tail,q,mapped)
    return out

def spec(n,g,q):return {'n':n,'circuit':g,'queries':{'basis_probabilities':q}}
def timed(f):t=time.perf_counter_ns();v=f();return v,time.perf_counter_ns()-t

def panel(reps):
    rows=[]
    for name,n,g,a,b,bounds,known in cases():
        row={'name':name,'n':n,'gates':len(g),'source_sha256':r4.digest([n,g]),'a':a,'b':b,'budgets':bounds,'r3':[],'r4':[],'dense':[],'reference':None}
        for rep in range(reps):
            # Alternate execution order to avoid systematically favoring R4.
            for method in ('r3','r4') if rep%2 else ('r4','r3'):
                cls=r3.PreparedExactPortfolio if method=='r3' else r4.PreparedPortfolioR4
                obj,t=timed(lambda:cls(n,g,**bounds));cold,c=timed(lambda:obj.query(a));novel,z=timed(lambda:obj.query(b));warm,w=timed(lambda:obj.query(b))
                if cold['status']=='EXACT' and novel['status']=='EXACT':assert novel['probabilities']==warm['probabilities']
                row[method].append({'prepare_ns':t,'cold_ns':c,'novel_ns':z,'warm_ns':w,'cold_status':cold['status'],'novel_status':novel['status'],'warm_status':warm['status']})
                row[method+'_cold']=cold;row[method+'_novel']=novel
            if n<=12:
                def dense():
                    v,h=r3.dense_exact(n,g);return [r3.amplitude_probability(v[j],h) for j in a+b]
                ref,dt=timed(dense);row['dense'].append(dt);row['reference']='exact dense'
            elif known:ref=analytic(n,*known,a+b);row['reference']='analytic monomial-product'
            else:ref=None
            for key in ('cold','novel'):
                left=row['r3_'+key];right=row['r4_'+key]
                if left['status']==right['status']=='EXACT':assert left['probabilities']==right['probabilities'],name
            if ref is not None:
                for method in ('r3','r4'):
                    if row[method+'_cold']['status']==row[method+'_novel']['status']=='EXACT':assert row[method+'_cold']['probabilities']+row[method+'_novel']['probabilities']==ref,name
        # Full compact R4 result retained; baseline large certificates already
        # preserved in its source checkpoint; retain status/probabilities only.
        for k in ('r3_cold','r3_novel'):
            r=row[k];row[k]={x:r[x] for x in ('status','probabilities','backend_counts') if x in r}
        for field in ('cold','novel','warm'):
            if all(x[field+'_status']=='EXACT' for method in ('r3','r4') for x in row[method]):
                row[field+'_speedup']=statistics.median(x[field+'_ns']+(x['prepare_ns'] if field=='cold' else 0) for x in row['r3'])/statistics.median(x[field+'_ns']+(x['prepare_ns'] if field=='cold' else 0) for x in row['r4'])
        if row['dense']:
            row['r4_vs_dense_speedup']=statistics.median(row['dense'])/statistics.median(x['prepare_ns']+x['cold_ns']+x['novel_ns'] for x in row['r4'])
        print(name,row['r4_cold']['status'],row.get('cold_speedup'),row.get('novel_speedup'),row.get('warm_speedup'),flush=True);rows.append(row)
    from axiom_gtc import exact_frame_simulator,exact_batch_readout,exact_factored_batch_readout
    from scientia_x import quantum_path_discovery
    from apedp_dyn import vqc_batch_verifier
    modules=(r3,r4,exact_frame_simulator,exact_batch_readout,exact_factored_batch_readout,quantum_path_discovery,vqc_batch_verifier)
    return {'source_sha256':{m.__name__:hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest() for m in modules},'seed':SEED,'reps':reps,'scope':'same dependencies both versions; R3 and R4 prepared API, cold includes certificate; novel new global labels; warm same previous list; dense reference computes both sets once','rows':rows}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('out',type=Path);a.add_argument('--reps',type=int,default=3);x=a.parse_args();d=panel(x.reps);x.out.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
