"""AXIOM-NEXUS R3: exact reversible parity-frame tree search on two actual
R2 GF(4096) components. Fixed tensor rank; all dirty inputs are certified.

run_study(repos) runs the full deterministic bounded portfolio. The existing
R2 source adapter is required, together with the immutable baseline fixture.
No external simulator, no private artifacts, no full-decoder score claim.
"""
from __future__ import annotations
import copy, hashlib, json, random, re, subprocess, sys, tempfile, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
P=Path(__file__).resolve().parent
try:
    from . import geometry_upgrade as r2
except ImportError:
    import geometry_upgrade as r2
FIXTURE_SHA='d220a5717ee7e76a9c67a76a005e3df3e5fcc58ca22766f045314aa9ff16c15a'
BASE_SEED=202612311315
TREE_SEED=202612311450
def fixture():
    raw=(P/'geometry-r2-baseline.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=FIXTURE_SHA:raise ValueError('R2 baseline fixture digest')
    return json.loads(raw)
def seed_plan(row):
    # Recover the exact rank-one term order and active pivots from R2's
    # actual emitted gates, not from compiler metadata alone.
    p=row['payload'];A=[[1<<i for i in range(12)]for k in range(3)]
    terms=p['terms'];gates=p['gates'];piv=[[]for k in range(3)];ids=[]
    for op,*q in gates:
        if op=='CX':
            a,b=q;k=a//12;assert k==b//12
            if k==2:a,b=b,a
            A[k][b%12]^=A[k][a%12]
        elif op=='CCX':
            v=[A[k][q[k]%12]for k in range(3)]
            j=terms.index(v);ids.append(j)
            for k in range(3):piv[k].append(q[k]%12)
        else:raise ValueError(op)
    assert sorted(ids)==list(range(42)) and A==[[1<<i for i in range(12)]for k in range(3)]
    return '0 0 0 0\n'+'\n'.join(' '.join(map(str,t))for t in [ids,*piv])+'\n'
def parse_tree(path):
    z=[list(map(int,l.split()))for l in path.read_text().splitlines()]
    assert len(z)==134
    total,active,cleanup,trials=z[0];order=z[1];piv=z[2:5]
    assert sorted(order)==list(range(42)) and all(len(q)==42 for q in piv)
    def pairs(l):assert len(l)==1+2*l[0];return list(zip(l[1::2],l[2::2]))
    end=[pairs(l)for l in z[5:8]]
    walk=[[pairs(l)for l in z[8+42*k:8+42*(k+1)]]for k in range(3)]
    return dict(total=total,active=active,cleanup=cleanup,trials=trials,order=order,piv=piv,end=end,walk=walk)
def emit_tree(terms,plan):
    rows=[[1<<i for i in range(12)]for _ in range(3)];g=[]
    def cx(k,a,b):
        assert 0<=a<12 and 0<=b<12 and a!=b
        rows[k][b]^=rows[k][a]
        if k==2:a,b=b,a
        g.append(['CX',12*k+a,12*k+b])
    for t,j in enumerate(plan['order']):
        pvs=[]
        for k in range(3):
            p=plan['piv'][k][t]
            c=r2.coeff(rows[k],terms[j][k]);remain=c
            assert c>>p&1 and len(plan['walk'][k][t])==c.bit_count()-1
            for a,b in plan['walk'][k][t]:
                assert a!=p and remain>>a&1 and remain>>b&1
                cx(k,a,b);remain^=1<<a
            assert remain==1<<p and rows[k][p]==terms[j][k]
            pvs.append(12*k+p)
        g.append(['CCX',*pvs])
    assert sum(x[0]=='CX'for x in g)==plan['active']
    for k in range(3):
        for a,b in plan['end'][k]:cx(k,a,b)
        assert rows[k]==[1<<i for i in range(12)]
    assert sum(x[0]=='CX'for x in g)==plan['total'] and sum(x[0]=='CCX'for x in g)==42
    return g
def commute(a,b):
    # Positive-control XOR gates commute exactly under this sufficient
    # dependency criterion; conservative for all multi-control pairs.
    return a[-1] not in b[1:-1] and b[-1] not in a[1:-1]

def commute_schedule(gates,seed,trials=96):
    # Remove identical CX pairs separated exclusively by commuting gates.
    reduced=[];removed=0
    for gate in gates:
        if gate[0]=='CX':
            match=None
            for i in range(len(reduced)-1,-1,-1):
                prev=reduced[i]
                if prev==gate:match=i;break
                if not commute(prev,gate):break
            if match is not None:
                reduced.pop(match);removed+=2;continue
        reduced.append(gate)
    n=len(reduced);gr=[[]for _ in range(n)];indeg=[0]*n
    for i in range(n):
        for j in range(i+1,n):
            if not commute(reduced[i],reduced[j]):gr[i].append(j);indeg[j]+=1
    crit=[1]*n
    for i in range(n-1,-1,-1):
        if gr[i]:crit[i]=1+max(crit[j]for j in gr[i])
    qs=[g[1:]for g in reduced];rng=random.Random(seed)
    best=reduced;bdepth=r2.resources(best)['wire_dependency_depth']
    for trial in range(trials):
        rem=indeg.copy();ready=[i for i in range(n)if rem[i]==0];last=[0]*36;order=[]
        noise=[rng.randrange(31)for _ in range(n)]
        variant=trial%8
        for _ in range(n):
            def priority(i):
                t=max(last[q]for q in qs[i])
                # Fixed portfolio: earliest feasible, criticality and bounded
                # jitter; no correctness, timing or holdout signal.
                if variant==0:return (t,-crit[i],noise[i],i)
                if variant==1:return (t+1-crit[i]/4,-crit[i],noise[i],i)
                if variant==2:return (t+1-crit[i]/8,-crit[i],noise[i],i)
                if variant==3:return (t+1-crit[i]/2,-crit[i],noise[i],i)
                if variant==4:return (t*16-crit[i]*3+noise[i],i)
                if variant==5:return (t*16-crit[i]*2+noise[i],i)
                if variant==6:return (t*16-crit[i]*4+noise[i],i)
                return (t*16-crit[i]+noise[i],i)
            i=min(ready,key=priority);ready.remove(i)
            order.append(i);d=1+max(last[q]for q in qs[i])
            for q in qs[i]:last[q]=d
            for j in gr[i]:
                rem[j]-=1
                if rem[j]==0:ready.append(j)
        depth=max(last)
        if depth<bdepth:
            bdepth=depth;best=[reduced[i]for i in order]
    assert r2.resources(best)['cx']==r2.resources(gates)['cx']-removed
    return best,dict(schedules_executed=trials,commuting_cx_removed=removed,noncommuting_dependency_edges=sum(map(len,gr)),base_depth=r2.resources(gates)['wire_dependency_depth'],final_depth=bdepth)

def check_candidate(old,g,gtc,ap):
    complete=copy.deepcopy(old);complete['gates']=g;complete['resources']=gtc.gate_resources(g,36)
    proof=ap.verify_ff(complete)
    assert proof['status']=='EXACT_FF_ISOTOPY_TENSOR_AND_UNITARY'
    assert r2.symbolic(g)==r2.expected_anf(old['source_tensor'])
    return complete,proof
def run_command(args):
    t=time.monotonic();z=subprocess.run([str(x)for x in args],check=True,capture_output=True,text=True)
    return z.stdout,round((time.monotonic()-t)*1000)
def verify_plans(repos,work):
    """Verify completed plan receipts using actual pinned companion source.
    This entry point intentionally accepts only concrete plan files; caller
    owns their execution provenance. The default run_study generates them.
    """
    sources=r2.init(repos)
    from axiom_gtc import axiom_ir_ff as gtc
    from apedp_dyn import axiom_ir_certificate as ap
    from apedp_dyn import omega_field_isotopy_certificate as tensor_check
    from scientia_x import omega_ir_field_search as search
    base=fixture();rows=[];begin=time.monotonic();panels=[]
    for i in range(2):
        rng=random.Random(3107322026+i)
        # Exclude duplicate panel triples, and use distinct seed from R2.
        sample={(rng.randrange(4096),rng.randrange(4096),rng.randrange(4096))for _ in range(2048)}
        assert len(sample)==2048
        sample=sorted(sample)+[(1<<i,1<<j,rng.randrange(4096))for i in range(12)for j in range(12)]
        assert len(set(sample))==len(sample)
        panels.append(sample)
    for label,row in enumerate(base['rows']):
        old=row['payload'];terms=old['terms'];f=old['field'];T=old['source_tensor'];cols=f['left_to_poly']
        proposed=next(search.candidates(generators=1)if label==0 else search.gf4_candidates(generators=1));raw_terms=proposed['terms']
        transformed=[[sum(r2.dot(a,v)<<i for i,v in enumerate(cols)),b,z]for a,b,z in raw_terms];assert transformed==terms
        assert [[r2.mul(x,1<<j)for j in range(12)]for x in cols]==T;tensor_check.verify_terms(T,terms)
        assert r2.digest(terms)==row['transported_terms_sha256'] and r2.digest(T)==row['input_tensor_sha256']
        assert r2.resources(old['gates'])==row['r2_resources'];check_candidate(old,old['gates'],gtc,ap)
        candidates=[];res=r2.resources(old['gates']);candidates.append(('r2-fallback',0,res,old['gates'],None,None))
        for kind,name in [('terminal',f'new{label}'),('tree',f'tree{label}-0'),('tree',f'tree{label}-1')]:
            path=work/(name+'.plan');plan=(parse_tree(path)if kind=='tree'else r2.parse_plan(path))
            g=emit_tree(terms,plan)if kind=='tree'else r2.emit(terms,plan);new=r2.resources(g)
            complete,proof=check_candidate(old,g,gtc,ap)
            log=(work/((f'run{label}'if kind=='terminal'else name)+'.log')).read_text().splitlines()
            assert any(line.startswith('final ') and f"trials {plan['trials']} " in line for line in log)
            candidates.append((name,plan['trials'],new,g,proof,log))
        # Admission requires strict Pareto in count/depth and exact same rank.
        admissible=[c for c in candidates if c[2]['cx']<=res['cx'] and c[2]['wire_dependency_depth']<=res['wire_dependency_depth'] and c[2]['ccx']==42 and c[2]['width']==36 and c[2]['scratch']==0]
        winner=min(admissible,key=lambda c:(c[2]['cx'],c[2]['wire_dependency_depth'],c[0]))
        name,_,new,g,proof,_=winner
        improved,schedule=commute_schedule(g,202612311905+label)
        check_candidate(old,improved,gtc,ap)
        rr=r2.resources(improved);assert rr['cx']<=new['cx'] and rr['wire_dependency_depth']<=new['wire_dependency_depth']
        if rr!=new:name+='-commuting';g=improved;new=rr
        complete,proof=check_candidate(old,g,gtc,ap)
        errors=0
        for a,b,t0 in panels[label]:
            ins=a|(b<<12)|(t0<<24)
            want=ins^(r2.mul(r2.lin(cols,a),b)<<24);errors+=r2.literal(g,ins)!=want
        target=r2.expected_anf(T);omitted=sum(r2.symbolic(g[:i]+g[i+1:])!=target for i in range(len(g)))
        wrong=[([q[0],q[2],q[1]]if q[0]=='CX'and q[1]>=24 and q[2]>=24 else q)for q in g]
        wrong_dual=r2.symbolic(wrong)!=target
        bad=copy.deepcopy(complete);bad['gates'].append(['CZ',0,1]);bad['resources']=gtc.gate_resources(bad['gates'],36);bad_phase=r2.refuse(lambda:ap.verify_ff(bad))
        bad=copy.deepcopy(complete);bad['gates']=g[1:];bad['resources']=gtc.gate_resources(bad['gates'],36);bad_omission=r2.refuse(lambda:ap.verify_ff(bad))
        exact=errors==0 and omitted==len(g) and wrong_dual and bad_phase and bad_omission
        rows.append(dict(label=label,frobenius_power=row['frobenius_power'],r2_resources=res,r3_resources=new,r3_selected_policy=name,
            portfolio=[dict(policy=n,actual_trials=t,resources=r,admissible=c in admissible,log=log)for c in candidates for n,t,r,gg,pp,log in [c]],
            commuting_optimization=schedule,fresh_holdout_pairs=len(panels[label]),holdout_commitment=r2.digest(panels[label]),mismatches=errors,
            all_gate_omissions_rejected=omitted,omission_total=len(g),wrong_dual_refused=wrong_dual,phase_tamper_refused=bad_phase,apedp_omission_refused=bad_omission,
            exact_anf_assignments_analytically_certified=2**36,best_payload=r2.jsonable(complete),independent_ff_receipt=r2.jsonable(proof),
            passed=exact,strict_improvement=new['cx']<res['cx']or new['wire_dependency_depth']<res['wire_dependency_depth']))
    return dict(passed=all(r['passed']for r in rows),strict_improvements=sum(r['strict_improvement']for r in rows),scope='Two pinned actual GF4096 multiplication tensors: strict local Pareto selection; exact arbitrary dirty-target Boolean basis semantics; no full decoder score, physical speedup, lower rank or universal optimality claim.',
        sources=sources,r2_baseline_fixture_sha256=FIXTURE_SHA,r2_study_sha256=base['r2_study_sha256'],r2_evidence_id=base['r2_evidence_id'],
        actual_search_attempts=sum(c['actual_trials']for row in rows for c in row['portfolio']),verification_ms=round((time.monotonic()-begin)*1000),rows=rows)

def run_study(repos,*,first_trials=120000,tree_trials=220000,workers=4):
    begin=time.monotonic();base=fixture()
    with tempfile.TemporaryDirectory(prefix='nexus-geometry-r3-')as td:
        w=Path(td)
        for name,path in [('terminal','geometry_r3.cpp'),('tree','tree_search.cpp')]:
            run_command(['g++','-O3','-std=c++17',P/path,'-o',w/name])
        for row in base['rows']:
            i=row['label'];terms=row['payload']['terms']
            (w/f'terms{i}.txt').write_text('\n'.join(' '.join(map(str,t))for t in terms)+'\n')
            (w/f'seed{i}.plan').write_text(seed_plan(row))
        def one(kind,i,j=None):
            if kind=='terminal':name=f'new{i}';seed=f'seed{i}';log=f'run{i}';n=first_trials;rand=BASE_SEED+i
            else:name=f'tree{i}-{j}';seed=f'new{i}';log=name;n=tree_trials;rand=TREE_SEED+i*10+j
            s,ms=run_command([w/kind,w/f'terms{i}.txt',w/(seed+'.plan'),w/(name+'.plan'),n,rand])
            (w/(log+'.log')).write_text(s);return (name,ms)
        with ThreadPoolExecutor(max_workers=workers)as pool:
            durations=dict(pool.map(lambda i:one('terminal',i),range(2)))
        with ThreadPoolExecutor(max_workers=workers)as pool:
            durations.update(pool.map(lambda t:one('tree',*t),[(i,j)for i in range(2)for j in range(2)]))
        result=verify_plans(repos,w);result['search_wall_ms_by_candidate']=durations;result['elapsed_ms']=round((time.monotonic()-begin)*1000)
        return result

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--repo-root',required=True,type=Path);parser.add_argument('--existing-plans',type=Path);parser.add_argument('--output',required=True,type=Path);parser.add_argument('--tree-trials',type=int,default=220000)
    arg=parser.parse_args();repos={k:str((arg.repo_root/k).resolve())for k in r2.PINS}
    result=verify_plans(repos,arg.existing_plans)if arg.existing_plans else run_study(repos,tree_trials=arg.tree_trials)
    arg.output.write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps({k:v for k,v in result.items()if k not in ('sources','rows')},indent=2))
    print([(x['label'],x['r2_resources'],x['r3_resources'],x['fresh_holdout_pairs'],x['all_gate_omissions_rejected'])for x in result['rows']]);assert result['passed']
