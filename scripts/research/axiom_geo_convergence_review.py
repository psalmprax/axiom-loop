"""Audit the immutable root, every accepted native checkpoint and the final
bounded plateau, then independently read back and simulate final KMB bytes."""
import json,argparse,subprocess
from pathlib import Path
from axiom_geo_convergence_loop import sha,metric,safe
from axiom_geo_r52_binary_review import decode
from axiom_geo_chart_schedule import independent_poly
from axiom_geo_r52_refeed import count,full_native_test
def run(state_path,root,block_summary,depth_tool,seed):
    state=json.loads(state_path.read_text());w=state_path.parent
    assert state['audit_version']==4
    assert state['status']=='converged_bounded_neighbourhood' and state['stalls']>=2
    assert sha(root)==state['root_sha']
    initial=decode(root);P=independent_poly(initial,288);past=metric(initial)
    seen={state['root_sha']};accepted=[];tested=0;random=0;post=0;effective=0
    for r in state['rounds']:
        assert tuple(r['before'])==past
        z=r['report'];tested+=z.get('deterministic_trials',0);random+=z.get('random_trials',0);post+=z.get('shortlist_tested',0)
        if r['accepted']:
            q=w/r['binary'];assert q.parent==w and sha(q)==r['sha'] and r['sha']not in seen
            g=decode(q);assert metric(g)==tuple(r['after']) and safe(metric(g),past)
            assert independent_poly(g,288)==P and sum(x[0]==49 for x in g)==594
            n=r['native'];assert n['active_t']==594 and not any(n[t]for t in ('value_errors','phase_errors','restoration_errors'))
            seen.add(r['sha']);past=metric(g);accepted.append(dict(round=r['round'],cost=past,sha=r['sha'],shots=n['shots']))
        else:assert tuple(r['after'])==past
    tail=state['rounds'][-3:]
    assert len(tail)==3 and all(not r['accepted'] and r.get('audit_version',1)>=2 and r['report']['complete_neighbourhood']and r['report']['shortlist_tested']>0 for r in tail)
    assert all(tuple(r['before'])==past for r in tail)
    assert tail[-1].get('confirmation') and tail[-1]['report']['random_trials']==4*state['config']['random_trials']
    if state.get('lookahead_audit',{}).get('source_sha')==state['current_sha']:
        a=state['lookahead_audit'];assert a['source_sha']==state['current_sha'] and not a['improvement'] and len(a['paths'])==6
    else:assert all(len(r['report']['sweep_paths'])==6 and not any(x['improves']for x in r['report']['sweep_paths'])for r in tail)
    final=w/'converged.kmb';assert sha(final)==state['final_sha']==state['current_sha'];g=decode(final)
    assert independent_poly(g,288)==P and metric(g)==past and independent_poly(g+[(17,216)],288)!=P
    d0,d1=(json.loads(subprocess.check_output([str(depth_tool),str(p)],text=True))for p in (root,final))
    assert d0['reaction_depth']==d1['reaction_depth']==1 and d0['qubits']==d1['qubits']==288
    meta=json.loads(block_summary.read_text());row=next(r for r in meta['cases']if r['label']==state['label'])
    args=(row['normalizer'],row['offset'],row['pairs'],row['node'],seed,1024)
    a=full_native_test(initial,*args,binary=root);b=full_native_test(g,*args,binary=final)
    return dict(label=state['label'],root_sha=state['root_sha'],final_sha=state['final_sha'],before=metric(initial),after=past,accepted_rounds=accepted,all_rounds=len(state['rounds']),deterministic_trials=tested,random_trials=random,post_resynthesis_candidates=post,valid_final_plateau=True,root_depth=d0,final_depth=d1,final_native=b,matched_native=a,checkpoint_shots=sum(r['shots']for r in accepted),scope='bounded-local fixed point, not globally minimal')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('state','root','block_summary','depth_tool','output'):p.add_argument(x,type=Path)
    p.add_argument('--seed',type=int,required=True);a=p.parse_args()
    res=run(a.state,a.root,a.block_summary,a.depth_tool,a.seed);a.output.write_text(json.dumps(res,indent=2)+'\n');print({k:v for k,v in res.items()if k not in('accepted_rounds','root_depth','final_depth')})
