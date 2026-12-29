"""Continuous monotone exact R52 geometry optimization to a declared plateau.

No timer or external scheduling. Each accepted literal binary is the next
input; each acceptance requires whole-polynomial equivalence to the immutable
root, native replay, fixed width/CCX/depth and no CX-equivalent regression.
A plateau means two consecutive complete bounded search rounds on the same
operator plus a 4x-random, 2x-shortlist confirmation with no improvement, not a proof of globally minimal gate count.
"""
from pathlib import Path
import argparse,random,math,json,hashlib,time,heapq,shutil
from axiom_loop.geometry.convergence import optimize_runs,commute_sweep,tile_cost,feasible_pivots,sweep_paths
from axiom_loop.geometry.frame_reentry import project_literal,recover_factors,ordered_schedule,prune_pairs
from axiom_loop.geometry.rectangular_geometry import literal_bilinear_table,infer_rectangular,expand_tile,fuse_linear_inputs
from axiom_loop.geometry.field_geometry import verify_terms
from axiom_loop.geometry.bilinear_native import circuit_text,bits
from axiom_geo_r52_binary_review import decode
from axiom_geo_r52_refeed import count,full_native_test
from axiom_geo_chart_schedule import independent_poly
from axiom_geo_r5_refeed import depth

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def atomic(p,d):
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(d,indent=2)+'\n');tmp.replace(p)
def metric(g):
    c=count(g);return c['operations'],c['cx']+3*c['swap']
def safe(c,base):return c[0]<base[0] and c[1]<=base[1]

def analyze(full):
    single,rect,images=project_literal(full)
    T=literal_bilinear_table(rect,48,144,72);chart=infer_rectangular(T)
    if chart is None or chart['width']!=24 or expand_tile(single,chart)!=rect:raise ValueError("unrecognized literal tile")
    terms,piv=recover_factors(single)
    assert len(terms)==99 and verify_terms(chart['tile'],terms)
    assert independent_poly(full,288)==independent_poly(fuse_linear_inputs(rect,48,144,72,images)[0],288)
    return single,chart,images,terms,piv

def search(single,chart,images,terms,pivot,base,seed,random_trials,shortlist):
    """Complete finite coordinate-neighbourhood audit, followed by bounded
    random trajectory search. Cost is exact expanded construction cost.
    Wider affine resynthesis is applied to the best fixed-size shortlist."""
    r=random.Random(seed);seen=set();best=None;records=[];calls=0
    def consider(label,ops):
        nonlocal best
        sc=tile_cost(ops,images)
        if not safe(sc,base):return
        if best is not None and sc>=best[0]:return
        rect=expand_tile(ops,chart);full,_=fuse_linear_inputs(rect,48,144,72,images)
        if metric(full)!=sc:raise AssertionError("expanded cost")
        if depth(full)>1:return
        best=(sc,full,label)
        records.append(dict(label=label,cost=sc))
    # Structural closure comes first. If it wins, immediately re-feed; the
    # exhaustive coordinate neighbourhood is mandatory before any plateau.
    for label,ops in [('literal',single),('sweep-right',commute_sweep(single)),('sweep-left',commute_sweep(single,True))]:
        for suffix,g in [('pairs',prune_pairs(ops)[0]),('linear',optimize_runs(prune_pairs(ops)[0]))]:
            consider(label+'-'+suffix,prune_pairs(g)[0])
    if best is not None:return best,dict(phase='structural',complete_neighbourhood=False,deterministic_trials=0,random_trials=0,screened=records)
    lookahead=[]
    for label,ops in sweep_paths(single):
        sc=tile_cost(ops,images);lookahead.append(dict(path=label,cost=sc,improves=safe(sc,base)))
        consider('lookahead-'+label,ops)
    if best is not None:return best,dict(phase='lookahead',complete_neighbourhood=False,deterministic_trials=0,random_trials=0,sweep_paths=lookahead,screened=records)
    order=list(range(99));replay,prefs=ordered_schedule(terms,order,pivot,lookahead=24,penalty=.2,dynamic_terminal=True)
    mask=feasible_pivots(terms,order,prefs);top=[];by_family={};seqid=0;det=0;raw_wins=0;best_raw=None
    def offer(label,ops):
        nonlocal seqid,raw_wins,best_raw
        sc=tile_cost(ops,images);seqid+=1
        if safe(sc,base):
            raw_wins+=1
            if best_raw is None or sc<best_raw:best_raw=sc
        key=tuple(ops)
        if key in seen:return sc
        seen.add(key)
        # Keep the best raw candidates even if raw cost regresses. The
        # subsequent exact affine closure can erase a large reconstruction
        # penalty, so filtering on raw cost would cause a false plateau.
        item=(-sc[0],-sc[1],seqid,label,ops)
        if len(top)<shortlist:heapq.heappush(top,item)
        elif item>top[0]:heapq.heapreplace(top,item)
        family=label.split('-')[0]
        if family not in by_family or item>by_family[family]:by_family[family]=item
        return sc
    offer('parent-replay',replay)
    # Exhaustive finite move family: every adjacent exchange, every insertion
    # by 2 or 3 positions in either direction, and every valid single-pivot
    # alternative in the reconstructed replay trajectory.
    for i in range(98):
        q=order[:];q[i],q[i+1]=q[i+1],q[i]
        g,_=ordered_schedule(terms,q,prefs,lookahead=24,penalty=.2,dynamic_terminal=True);offer(f'adj-{i}',g);det+=1
    for i in range(99):
        for d in (-3,-2,2,3):
            j=i+d
            if not 0<=j<99:continue
            q=order[:];q.insert(j,q.pop(i))
            g,_=ordered_schedule(terms,q,prefs,lookahead=24,penalty=.2,dynamic_terminal=True);offer(f'insert-{i}-{j}',g);det+=1
        for lane in range(3):
            for p in bits(mask[i][lane]):
                if p==prefs[i][lane]:continue
                q=prefs[:];z=list(q[i]);z[lane]=p;q[i]=tuple(z)
                g,_=ordered_schedule(terms,order,q,lookahead=24,penalty=.2,dynamic_terminal=True);offer(f'pivot-{i}-{lane}-{p}',g);det+=1
    # Larger mutations: finite seed-dependent exploration. Admission does not
    # depend on annealing or an estimated cost.
    cur=(order,prefs,tile_cost(replay,images)[0])
    for q in range(random_trials):
        oldorder,oldpref,cost=cur;seq=oldorder[:];pr=oldpref[:]
        a=r.randrange(99)
        if q%4==0:
            b=max(0,min(98,a+r.randint(-10,10)));seq[a],seq[b]=seq[b],seq[a]
        elif q%4==1:
            b=r.randrange(99);seq.insert(b,seq.pop(a))
        elif q%4==2:
            j=seq[a];z=list(pr[j]);z[r.randrange(3)]=r.randrange(-1,24);pr[j]=tuple(z)
        else:
            for j in r.sample(range(99),r.randint(1,4)):pr[j]=(-1,-1,-1)
        g,p=ordered_schedule(terms,seq,pr,lookahead=(8,24,99)[(q//4)%3],penalty=(0,.2,.5)[(q//12)%3],dynamic_terminal=True)
        sc=offer(f'walk-{q}',g);v=sc[0];temp=max(1,24*(1-q/max(1,random_trials)))
        if v<=cost or r.random()<math.exp(min(0,(cost-v)/temp)):cur=(seq,p,v)
    selected={z[2]:z for z in top+list(by_family.values())}
    assert selected, "empty post-resynthesis audit"
    for _,_,_,label,g in sorted(selected.values(),reverse=True):
        consider(label+'-raw',g)
        a=prune_pairs(g)[0]
        consider(label+'-pairs',a)
        a=optimize_runs(a);consider(label+'-linear',prune_pairs(a)[0])
        for reverse in (False,True):
            b=commute_sweep(a,reverse);b=prune_pairs(optimize_runs(prune_pairs(b)[0]))[0]
            consider(label+('-left'if reverse else'-right'),b)
    return best,dict(phase='coordinate',complete_neighbourhood=True,deterministic_trials=det,random_trials=random_trials,distinct_trajectories=len(seen),raw_wins=raw_wins,best_raw=best_raw,shortlist_tested=len(selected),sweep_paths=lookahead,screened=records)

def validate(candidate,root_poly,base,row,path,seed,shots):
    """Atomic admission: equivalent to immutable root, physical costs and
    read-back exact, then actual original simulator replay."""
    import kickmix as km
    assert independent_poly(candidate,288)==root_poly
    assert sum(g[0]==49 for g in candidate)==594 and safe(metric(candidate),base) and depth(candidate)==1
    km.Circuit(circuit_text(candidate,48,168,72)).to_file(path,format='kmb')
    read=decode(path);assert read==candidate and independent_poly(read,288)==root_poly
    n=full_native_test(read,row['normalizer'],row['offset'],row['pairs'],row['node'],seed,shots,binary=path)
    assert n['active_t']==594 and n['value_errors']==n['phase_errors']==n['restoration_errors']==0
    return n

def run(o):
    source=Path(o.source).resolve();work=Path(o.work).resolve();work.mkdir(parents=True,exist_ok=True)
    x=json.loads(Path(o.root_summary).read_text());rr=next(r for r in x['cases']if r['label']==o.label);assert sha(source)==rr['candidate_sha']
    meta=json.loads(Path(o.block_summary).read_text());row=next(r for r in meta['cases']if r['label']==o.label)
    original=decode(source);root_poly=independent_poly(original,288);root_cost=metric(original);assert depth(original)==1
    state_path=work/'state.json'
    if state_path.exists():
        state=json.loads(state_path.read_text())
        assert state['root_sha']==sha(source)and state['root_cost']==list(root_cost)and state['label']==o.label
        config=dict(seed=o.seed,random_trials=o.random_trials,shortlist=o.shortlist,plateau=o.plateau)
        if state['config']!=config and not o.reopen:raise ValueError('search configuration changed; explicit --reopen required')
        current=work/state['current_file'];assert sha(current)==state['current_sha']
        g=decode(current);assert metric(g)==tuple(state['current_cost'])and independent_poly(g,288)==root_poly
        past=root_cost
        for h in state['rounds']:
            assert tuple(h['before'])==past
            if h['accepted']:
                assert safe(tuple(h['after']),past)
                q=work/h['binary'];assert q.parent==work and sha(q)==h['sha']
                old=decode(q);assert metric(old)==tuple(h['after']) and independent_poly(old,288)==root_poly
                past=tuple(h['after'])
            else:assert tuple(h['after'])==past
        assert past==metric(g)
        if state.get('audit_version',1)==1:
            state['audit_policy_history']=state.get('audit_policy_history',[])+[dict(through_round=len(state['rounds']),previous_version=state.get('audit_version',1),previous_status=state['status'],reason='Always screen nonempty post-resynthesis shortlist; reopen plateau')]
            state['audit_version']=2;state['status']='running';state['stalls']=0;atomic(state_path,state)
        if state.get('audit_version')==2:
            state['audit_policy_history']=state.get('audit_policy_history',[])+[dict(through_round=len(state['rounds']),previous_version=2,previous_status=state['status'],reason='Add bounded two/three-sweep lookahead')]
            state['audit_version']=3
            if state['status']=='converged_bounded_neighbourhood':
                single,chart,images,terms,pivs=analyze(g);base=metric(g)
                lookahead=[];found=None
                for label,ops in sweep_paths(single):
                    sc=tile_cost(ops,images);lookahead.append(dict(path=label,cost=sc,improves=safe(sc,base)))
                    if safe(sc,base)and (found is None or sc<found[0]):
                        full=fuse_linear_inputs(expand_tile(ops,chart),48,144,72,images)[0]
                        assert metric(full)==sc
                        found=(sc,full,label)
                state['lookahead_audit']=dict(source_sha=sha(current),paths=lookahead,improvement=found is not None)
                if found is not None:
                    i=len(state['rounds'])+1;cost,ops,label=found;path=work/f'round-{i:03d}.kmb'
                    n=validate(ops,root_poly,base,row,path,o.seed+1709*i,256)
                    current=path;state['current_file']=path.name;state['current_sha']=sha(path);state['current_cost']=cost;state['stalls']=0;state['status']='running'
                    state['rounds'].append(dict(round=i,audit_version=3,before=base,accepted=True,after=cost,method='lookahead-'+label,binary=path.name,sha=sha(path),native=n,report=dict(phase='lookahead',complete_neighbourhood=False,deterministic_trials=0,random_trials=0,sweep_paths=lookahead)))
            else:state['stalls']=0
            atomic(state_path,state)
        if state.get('audit_version')==3:
            state['audit_policy_history']=state.get('audit_policy_history',[])+[dict(through_round=len(state['rounds']),previous_version=3,previous_status=state['status'],reason='Mandatory 4x random / 2x shortlist confirmation')]
            state['audit_version']=4
            if state['status']=='converged_bounded_neighbourhood':state['status']='confirming'
            atomic(state_path,state)
        if state['status']=='budget_limit' and (not o.max_rounds or o.max_rounds>len(state['rounds'])):
            state['status']='confirming' if state['stalls']>=o.plateau else 'running';atomic(state_path,state)
        if o.reopen:
            state['audit_policy_history']=state.get('audit_policy_history',[])+[dict(through_round=len(state['rounds']),previous_version=state['audit_version'],previous_status=state['status'],previous_config=state['config'],reason='explicit new search epoch')]
            state['config']=config;state['status']='running';state['stalls']=0;atomic(state_path,state)
    else:
        current=work/'root.kmb';shutil.copyfile(source,current)
        state=dict(audit_version=4,label=o.label,root_sha=sha(source),root_cost=root_cost,current_file=current.name,current_sha=sha(current),current_cost=root_cost,stalls=0,rounds=[],status='running',config=dict(seed=o.seed,random_trials=o.random_trials,shortlist=o.shortlist,plateau=o.plateau))
        atomic(state_path,state)
    while state['status'] in ('running','confirming'):
        i=len(state['rounds'])+1
        if o.max_rounds and i>o.max_rounds:
            state['status']='budget_limit';atomic(state_path,state);break
        g=decode(current);single,chart,images,terms,piv=analyze(g)
        base=metric(g)
        confirmation=state['status']=='confirming'
        best,report=search(single,chart,images,terms,piv,base,o.seed+1009*i,o.random_trials*(4 if confirmation else 1),o.shortlist*(2 if confirmation else 1))
        rec=dict(round=i,audit_version=4,before=base,accepted=False,confirmation=confirmation,report=report)
        if best is not None:
            cost,ops,label=best;path=work/f'round-{i:03d}.kmb'
            n=validate(ops,root_poly,base,row,path,o.seed+1709*i,256)
            assert metric(ops)==cost
            current=path;state['current_file']=path.name;state['current_sha']=sha(path);state['current_cost']=cost;state['stalls']=0;state['status']='running'
            rec.update(accepted=True,after=cost,method=label,binary=path.name,sha=sha(path),native=n)
        else:
            assert report['complete_neighbourhood'] and report['shortlist_tested']>0;state['stalls']+=1
            rec['after']=base
            if state['stalls']>=o.plateau:state['status']='converged_bounded_neighbourhood' if confirmation else 'confirming'
        state['rounds'].append(rec);atomic(state_path,state)
        print(o.label,'round',i,rec['before'],'->',rec['after'],'accepted',rec['accepted'],'stalls',state['stalls'],'phase',report['phase'],'trials',report['deterministic_trials']+report['random_trials'],flush=True)
    final=work/('converged.kmb' if state['status']=='converged_bounded_neighbourhood' else 'best.kmb');shutil.copyfile(current,final)
    assert sha(final)==state['current_sha'] and independent_poly(decode(final),288)==root_poly
    native=full_native_test(decode(final),row['normalizer'],row['offset'],row['pairs'],row['node'],o.seed+95999,1024,binary=final)
    state['final_native']=native;state['final_sha']=sha(final);atomic(state_path,state)
    return state

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('source','root_summary','block_summary','work'):p.add_argument(x)
    p.add_argument('--label',required=True);p.add_argument('--seed',type=int,default=540000);p.add_argument('--random-trials',type=int,default=320);p.add_argument('--shortlist',type=int,default=5);p.add_argument('--plateau',type=int,default=2);p.add_argument('--max-rounds',type=int,default=0);p.add_argument('--reopen',action='store_true');a=p.parse_args()
    if a.plateau<2 or a.random_trials<1 or a.shortlist<1:raise ValueError("finite search settings")
    d=run(a);print(d['label'],d['status'],d['root_cost'],'->',d['current_cost'],flush=True)
