"""AXIOM-NEXUS R2: actual frozen R1 linked GF12 tensor portfolio.
Strict local component equivalence, not a complete native decoder or global optimum.
"""
from __future__ import annotations
import copy, hashlib, json, random, re, subprocess, sys, tempfile, time
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(__file__).resolve().parent
PINS={'axiom-loop':'91fe28bb09c20a22acb2413d4f656a30fd34bdf4','axiom-gtc':'eed94a2069f0011530ac3030bf68c30ec777ab29','science':'c21bfb37d480104425bac447fd7571a894779f3b','non-neural-program-search':'e7ea2c7980ba1a5fe3870c3f57b2158ebc36cab7'}
FROZEN_SHA='a3bf5e48a32b966e1bddd18dfbb672e1ba6c44e4708484f7f57244a397b19d5b'
STAGE_OPT='research/narrow889-multirow/rank42/multi.cpp'
SOURCES=[('axiom-loop',STAGE_OPT),('axiom-gtc','src/axiom_gtc/axiom_ir_ff.py'),('axiom-gtc','src/axiom_gtc/omega_dataflow_frames.py'),('science','apedp_dyn/axiom_ir_certificate.py'),('science','apedp_dyn/omega_field_isotopy_certificate.py'),('non-neural-program-search','src/scientia_x/omega_ir_field_search.py'),('axiom-loop','axiom_loop/quantum/verify.py'),('axiom-loop','axiom_loop/quantum/model.py')]

def sha(x):return hashlib.sha256(x).hexdigest()
def digest(x):return sha(json.dumps(x,sort_keys=True,separators=(',',':')).encode())
def jsonable(x):
    if type(x)in(list,tuple):return [jsonable(y)for y in x]
    if type(x)is dict:return {k:jsonable(v)for k,v in x.items()}
    if x is None or type(x)in(str,int,bool):return x
    raise TypeError(type(x))
def elapsed(t):return (time.perf_counter_ns()-t)//1000000

def init(repos):
    for slug,pin in PINS.items():
        root=Path(repos[slug]);assert subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()==pin
        base=root/'src' if slug in ('axiom-gtc','non-neural-program-search') else root
        if str(base)not in sys.path:sys.path.insert(0,str(base))
    return [{'repository':'psalmprax/'+r,'revision':PINS[r],'path':p,'sha256':sha((Path(repos[r])/p).read_bytes())}for r,p in SOURCES]

def frozen_pipeline():
    paths=[P.parent/'integration/runs/nexus-r1/pipeline.json',P.parents[1]/'runs/nexus-r1/pipeline.json',P/'pipeline-r1.json']
    for f in paths:
        if f.is_file():
            raw=f.read_bytes();assert sha(raw)==FROZEN_SHA
            return json.loads(raw)
    raise FileNotFoundError('pinned R1 pipeline receipt missing')

def mul(a,b,p=0x1053):
    v=0
    while b:
        if b&1:v^=a
        b>>=1;a<<=1
        if a&4096:a^=p
    return v

def dot(a,b):return (a&b).bit_count()&1
def lin(cols,x):
    v=0
    for i,c in enumerate(cols):
        if x>>i&1:v^=c
    return v

def coeff(rows,v):
    b={}
    for i,x in enumerate(rows):
        tag=1<<i
        while x:
            j=x.bit_length()-1
            if j in b:u,t=b[j];x^=u;tag^=t
            else:b[j]=(x,tag);break
        assert x
    t=0
    while v:
        j=v.bit_length()-1;x,k=b[j];v^=x;t^=k
    return t

def parse_plan(path):
    z=[list(map(int,l.split()))for l in path.read_text().splitlines()];assert len(z)in(8,12)
    total,active,cleanup,trials=z[0];order=z[1];piv=z[2:5];assert sorted(order)==list(range(42)) and all(len(q)==42 for q in piv)
    def pairs(l):assert len(l)==1+2*l[0];return list(zip(l[1::2],l[2::2]))
    end=[pairs(l)for l in z[5:8]];charts=z[8]if len(z)>8 else [0]*3
    pre=[pairs(l)for l in z[9:12]]if len(z)>8 else [[],[],[]]
    return dict(total=total,active=active,cleanup=cleanup,trials=trials,order=order,piv=piv,end=end,charts=charts,pre=pre)

def emit(terms,plan):
    rows=[[1<<i for i in range(12)]for _ in range(3)];g=[]
    def cx(k,a,b):
        assert a!=b;rows[k][b]^=rows[k][a]
        if k==2:a,b=b,a # output frame is dual, not a forward input map
        g.append(['CX',12*k+a,12*k+b])
    for k in range(3):
        for a,b in plan['pre'][k]:cx(k,a,b)
    for t,j in enumerate(plan['order']):
        pvs=[]
        for k in range(3):
            m=terms[j][k];p=plan['piv'][k][t];c=coeff(rows[k],m);assert c>>p&1
            for i in range(12):
                if i!=p and c>>i&1:cx(k,i,p)
            assert rows[k][p]==m;pvs.append(12*k+p)
        g.append(['CCX',*pvs])
    assert sum(x[0]=='CX'for x in g)==plan['active']
    for k in range(3):
        for a,b in plan['end'][k]:cx(k,a,b)
        assert rows[k]==[1<<i for i in range(12)]
    assert sum(x[0]=='CX'for x in g)==plan['total'] and sum(x[0]=='CCX'for x in g)==42
    return g

def resources(g):
    last=[0]*36
    for op,*qs in g:
        d=1+max(last[i]for i in qs)
        for i in qs:last[i]=d
    return {'cx':sum(g0[0]=='CX'for g0 in g),'ccx':sum(g0[0]=='CCX'for g0 in g),'width':36,'scratch':0,'wire_dependency_depth':max(last)}

def symbolic(gates):
    state=[{1<<i}for i in range(36)]
    for op,*qs in gates:
        if op=='CX':state[qs[1]]^=state[qs[0]]
        elif op=='CCX':
            a,b,c=qs;v=set()
            for i in state[a]:
                for j in state[b]:
                    k=i|j
                    if k in v:v.remove(k)
                    else:v.add(k)
            state[c]^=v
        else:raise ValueError(op)
    return state

def expected_anf(tensor):
    s=[{1<<i}for i in range(36)]
    for i in range(12):
        for j in range(12):
            for k in range(12):
                if tensor[i][j]>>k&1:s[24+k].add((1<<i)|(1<<(12+j)))
    return s

def literal(gates,state):
    for op,*q in gates:
        if op=='CX':state^=((state>>q[0])&1)<<q[1]
        elif op=='CCX':state^=((state>>q[0])&(state>>q[1])&1)<<q[2]
        else:raise ValueError(op)
    return state

def refuse(fn):
    try:fn()
    except (ValueError,AssertionError):return True
    return False

def command(args):
    t=time.perf_counter_ns();p=subprocess.run([str(x)for x in args],check=True,capture_output=True,text=True);return elapsed(t),p.stdout

def run_study(repos:dict)->dict:
    sources=init(repos);frozen=frozen_pipeline();from axiom_gtc import axiom_ir_ff as gtc
    from apedp_dyn import axiom_ir_certificate as ap
    from apedp_dyn import omega_field_isotopy_certificate as tensor_check
    from scientia_x import omega_ir_field_search as search
    rows=[];start=time.perf_counter_ns()
    # Freeze all fresh pairs before any search. They do not enter either objective or compiler.
    panels=[]
    for i in range(2):
        rng=random.Random(3107312026+i);panel=[(rng.randrange(4096),rng.randrange(4096),rng.randrange(4096))for _ in range(1024)]+[(1<<i,1<<j,rng.randrange(4096))for i in range(12)for j in range(12)];panels.append(panel)
    commitments=[digest(p)for p in panels]
    with tempfile.TemporaryDirectory(prefix='nexus-geometry-r2-')as td:
        work=Path(td);compile_ms=0
        for name,path in [('stage',Path(repos['axiom-loop'])/STAGE_OPT),('local',P/'local_search.cpp'),('chart',P/'chart_search.cpp')]:
            ms,_=command(['g++','-O3','-std=c++17',path,'-o',work/name]);compile_ms+=ms
        for label,t in enumerate(frozen['quantum_transfers']):
            old=t['candidate']['result']['compiled'];terms=old['terms'];f=old['field'];T=old['source_tensor'];cols=f['left_to_poly'];assert len(terms)==42
            # Re-obtain actual SCIENTIA proposal, not only archived terms. Bind the exact transported term list.
            qstart=time.perf_counter_ns();proposed=next(search.candidates(generators=1)if label==0 else search.gf4_candidates(generators=1));raw_terms=proposed['terms']
            transformed=[[sum(dot(a,v)<<i for i,v in enumerate(cols)),b,z]for a,b,z in raw_terms];assert transformed==terms
            direct_tensor=[[mul(x,1<<j)for j in range(12)]for x in cols];assert direct_tensor==T;tensor_check.verify_terms(T,terms);proposal_ms=elapsed(qstart)
            # Re-run actual R1 four-policy search, including full independent checks, for measured baseline cost.
            h=time.perf_counter_ns();r1=[]
            for policy in ('original','greedy','near','reverse'):
                payload=gtc.multiply_xor(f,T,policy=policy,seed=931,terms=terms);proof=ap.verify_ff(payload);assert proof['status']=='EXACT_FF_ISOTOPY_TENSOR_AND_UNITARY';r1.append(payload)
            r1_ms=elapsed(h);assert min(p['resources']['cx']for p in r1)==old['resources']['cx']
            original=resources(old['gates']);assert original['cx']==t['chosen']['cx']
            inp=work/'terms.txt';inp.write_text('\n'.join(' '.join(map(str,x))for x in terms)+'\n'+' '.join(map(str,range(42)))+'\n')
            stages=[];pool=[]
            for name,args,out in [('stage',[inp,work/'stage.plan',10000],work/'stage.plan'),('local',[inp,work/'stage.plan',work/'local.plan',30000],work/'local.plan'),('chart',[inp,work/'local.plan',work/'chart.plan',30000],work/'chart.plan')]:
                ms,log=command([work/name,*args]);plan=parse_plan(out);g=emit(terms,plan);res=resources(g);assert res['cx']==plan['total']
                # Independently certify exact arbitrary dirty-target ANF before candidate selection.
                h=time.perf_counter_ns();complete=copy.deepcopy(old);complete['gates']=g;complete['resources']=gtc.gate_resources(g,36);proof=ap.verify_ff(complete);assert symbolic(g)==expected_anf(T);verify_ms=elapsed(h)
                entry={'policy':name,'attempts':plan['trials'],'search_ms':ms,'verification_ms':verify_ms,'resources':res,'initial_frobenius_charts':plan['charts'],'log':log.splitlines(),'proof':jsonable(proof)}
                if name=='chart':
                    m=re.search(r'nonidentity_attempts (\d+) best_nonidentity (\d+)',log);assert m;entry['nonidentity_attempts']=int(m.group(1));entry['best_nonidentity_cx']=int(m.group(2))
                stages.append(entry);pool.append((res['cx'],res['wire_dependency_depth'],name,complete,proof))
            _,_,name,best,proof=min(pool,key=lambda x:x[:3]);g=best['gates'];best_r=resources(g);assert best_r['ccx']==42 and best_r['width']==36
            # Frozen fresh pair audit after best chosen solely by exact gate resource counts.
            h=time.perf_counter_ns();err=0
            for a,b,t0 in panels[label]:
                ins=a|(b<<12)|(t0<<24);want=ins^(mul(lin(cols,a),b)<<24);err+=literal(g,ins)!=want
            target=expected_anf(T);omitted=[]
            for i in range(len(g)):
                if symbolic(g[:i]+g[i+1:])!=target:omitted.append(i)
            # The old direct parity map is not valid if copied onto target without inverse-dual orientation.
            wrong=[([q[0],q[2],q[1]] if q[0]=='CX'and q[1]>=24 and q[2]>=24 else q)for q in g]
            wrong_dual=symbolic(wrong)!=target
            bad=copy.deepcopy(best);bad['gates'].append(['CZ',0,1]);bad['resources']=gtc.gate_resources(bad['gates'],36);bad_phase=refuse(lambda:ap.verify_ff(bad))
            bad=copy.deepcopy(best);bad['gates']=g[1:];bad['resources']=gtc.gate_resources(bad['gates'],36);bad_omission=refuse(lambda:ap.verify_ff(bad))
            holdout_ms=elapsed(h);proved=symbolic(g)==target and err==0 and len(omitted)==len(g) and wrong_dual and bad_phase and bad_omission
            row={'label':label,'frobenius_power':t['problem']['inputs']['frobenius_power'],'parent_receipt_id':digest(t['receipt']),'parent_receipt_ids':t['parent_receipt_ids'],'input_tensor_sha256':digest(T),'transported_terms_sha256':digest(terms),'scientia_proposal_ms':proposal_ms,'r1_replay_ms':r1_ms,'r1_resources':original,'r2_selected_policy':name,'r2_resources':best_r,'portfolio':stages,'holdout_commitment':commitments[label],'frozen_fresh_pairs':len(panels[label]),'mismatches':err,'signed_anf_exact':proved,'all_gate_omissions_rejected':len(omitted),'omission_total':len(g),'wrong_dual_refused':wrong_dual,'phase_tamper_refused':bad_phase,'apedp_omission_refused':bad_omission,'verify_holdout_and_omissions_ms':holdout_ms,'best_payload':jsonable(best),'independent_ff_receipt':jsonable(proof),'passed':proved and best_r['cx']<original['cx'] and best_r['ccx']==original['ccx'] and best_r['width']==original['width'] and best_r['wire_dependency_depth']<=original['wire_dependency_depth']}
            rows.append(row)
    return {'passed':all(r['passed']for r in rows),'scope':'Two actual frozen R1 linked GF12 SCIENTIA terms in their admitted charts, local exact reversible multiply-XOR upgrade; no full decoder/physical/shtuka/rank-optimum claim. R2 orchestration source is newly created and must be custody-bound separately, not misattributed to a stage producer.','sources':sources,'frozen_pipeline_sha256':FROZEN_SHA,'actual_search_attempts':sum(x['attempts']for r in rows for x in r['portfolio']),'compile_ms':compile_ms,'elapsed_ms':elapsed(start),'rows':rows}

if __name__=='__main__':
    repos={k:str(P.parent/'repositories'/k)for k in PINS};r=run_study(repos);(P/'receipt.json').write_text(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n');print(json.dumps({**{k:v for k,v in r.items()if k!='rows'},'rows':[{k:v for k,v in row.items()if k not in ('best_payload','independent_ff_receipt','portfolio')}for row in r['rows']]},indent=2));assert r['passed']
