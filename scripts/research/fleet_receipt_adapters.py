"""Recompute the aggregate and monotone chains from five native repository
receipts. This audit checks receipt structure independently of summaries,
not a new proof of each scientific invariant."""
import argparse,json,gzip,hashlib
from pathlib import Path
from axiom_fleet_audit import audit

def load(p):return json.load(gzip.open(p,'rt')if p.suffix=='.gz'else p.open())
def check(ok,msg):
    if not ok:raise ValueError(msg)
def gtc(d):
    check(d['candidate_rank']==d['baseline_rank']==84 and not d['accepted'],'rank promotion')
    for k in ('width','phase_errors','restoration_errors','total'):
        check(d['candidate_full_extraction'][k]==d['exact_full_extraction'][k],'full extraction mismatch')
    r=d['refinement']['12'];check(r['plateau']and r['initial_rank']==r['final_rank']==42,'GF12 plateau')
    for x in r['rounds']:
        check(x['left_directions']==4095 and x['complete_right_kernels']==49 and x['disjoint_dependency_optimum'],'GF12 exact span controls')
    return dict(passed=True,rank=d['baseline_rank'],full_weight_cases=d['full_weight_cases'],native_errors=d['candidate_full_extraction']['phase_errors']+d['candidate_full_extraction']['restoration_errors'])
def scientia(d):
    before=after=accepted=heldout=occ=0
    for g in d['evidence']:
        n=len(g['occurrences']);occ+=n;before+=n*g['initial_metric'];after+=n*g['final_metric']
        old=g['initial_metric'];sha=g['initial_sha256']
        for r in g['rounds']:
            check(r['before_metric']==old and r['before_sha256']==sha,'SCIENTIA-X chain')
            ok=[a for a in r['attempts']if a['decision']=='accepted'];heldout+=sum(a['decision']=='heldout_reject'for a in r['attempts'])
            if ok:
                check(len(ok)==1 and r['after_metric']<old and ok[0]['sha256']==r['after_sha256'],'SCIENTIA-X strict descent');accepted+=1
                for solver in ('bitwuzla','cvc5'):
                    check(ok[0]['reference_checks'][solver]['status']==ok[0]['incumbent_checks'][solver]['status']=='unsat','SCIENTIA-X proof')
                    check(ok[0]['negative_control'][solver]['status']=='sat','SCIENTIA-X negative')
            else:check(r['after_metric']==old and r['after_sha256']==sha,'SCIENTIA-X retention')
            old=r['after_metric'];sha=r['after_sha256']
        check(old==g['final_metric']and sha==g['final_sha256']and g['rounds'][-1]['before_metric']==g['rounds'][-1]['after_metric']and g['stop'],'SCIENTIA-X plateau')
    s=d['summary'];check((before,after,accepted,heldout,occ)==(s['occurrence_before'],s['occurrence_after'],s['accepted_rounds'],s['decisions']['heldout_reject'],s['occurrences']),'SCIENTIA-X aggregate')
    return dict(passed=True,before=before,after=after,accepted=accepted,heldout_rejected=heldout,occurrences=occ,plateaus=len(d['evidence']))
def loop(d):
    check(d['selection_frozen'],'model selected before holdout')
    old=d['baseline']['validation']['executions'];acc=0
    for r in d['rounds']:
        new=r['validation']['executions'];check(r['validation']['mismatches']==0,'validation error')
        if r['accepted']:check(new<old,'validation descent');old=new;acc+=1
        else:check(r['incumbent_metrics']['executions']==old,'validation retention')
    before=after=answers=cases=0
    for h in d['holdout']:
        b,s=h['baseline'],h['selected'];before+=b['executions'];after+=s['executions']
        check(b['mismatches']==s['mismatches']==0,'holdout mismatch')
        for k in ('exact','longest'):
            a,z=b['policies'][k],s['policies'][k]
            for field in ('answers','cases','judge_predictions','mismatches','observation_calls'):
                check(a[field]==z[field],f'policy {field} changed')
            answers+=z['answers'];cases+=z['cases']
    return dict(passed=True,before=before,after=after,answers=answers,cases=cases,accepted=acc)
def apedp(d):
    before=after=tree=final_tree=accepted=plateaus=points=0
    for e in d['rows']:
        check(e['exact'] and e['coefficient_offset_control_rejected']and e['domain_hole_control_rejected'],'APEDP proof/negative')
        n=e['numerical'];check(n['float_domain_disagreements']==n['high_domain_disagreements']==0,'APEDP domain disagreement');points+=n['points']
        before+=e['baseline_dag_ops'];after+=e['final_dag_ops'];tree+=e['baseline_tree_ops'];final_tree+=e['final_tree_ops'];old=e['baseline_dag_ops']
        for q in e['rounds']:
            check(q['before']==old,'APEDP chain')
            if q['accepted']:check(q['after']<old and q['proven_cheaper']>0,'APEDP descent');accepted+=1
            else:check(q['after']==old,'APEDP retention')
            old=q['after']
        check(old==e['final_dag_ops']and e['plateau'],'APEDP plateau');plateaus+=1
    s=d['summary'];check((before,after,tree,final_tree,accepted,plateaus,points)==(s['baseline_dag_ops'],s['final_dag_ops'],s['baseline_tree_ops'],s['final_tree_ops'],s['accepted_rewrites'],s['plateaux'],s['points']),'APEDP aggregate')
    return dict(passed=True,before=before,after=after,tree_before=tree,tree_after=final_tree,accepted=accepted,plateaus=plateaus,points=points)
def metrology(d):
    groups={};acc=plates=0
    for c in d['cases']:
        check(c['status']=='verified'and c['forgery_rejected']and c['independent_exact_replay'],'metrology exact/null/forgery')
        g=groups.setdefault(c['cohort'],dict(cases=0,work_before=0,work_after=0,bytes_before=0,bytes_after=0,accepted=0,plateaus=0));g['cases']+=1
        for m in c['models']:
            if c['expected_consistent']:
                check(m['status']=='untouched_consistent','consistent model modified');continue
            b,a=m['before'],m['after'];g['work_before']+=b[0];g['work_after']+=a[0];g['bytes_before']+=b[2];g['bytes_after']+=a[2]
            old=b
            for r in m['rounds']:
                check(r['before']==old and r['invalid_candidates']==0,'metrology chain')
                if r['accepted']:check(tuple(r['after'])<tuple(old),'metrology descent');acc+=1;g['accepted']+=1
                else:check(r['after']==old,'metrology retention')
                old=r['after']
            check(old==a and m['plateau']and not m['dependence_budget_hit']and not m['pair_search_truncated'],'metrology plateau')
            plates+=1;g['plateaus']+=1
    for k,v in groups.items():
        check(all(d['cohorts'][k][a]==b for a,b in v.items()),'metrology aggregate '+k)
    return dict(passed=True,groups=groups,cases=len(d['cases']),accepted=acc,plateaus=plates)
def main(root):
    F={'gtc':(gtc,'gtc.json'),'scientia':(scientia,'scientia.json.gz'),'loop':(loop,'loop.json'),'apedp':(apedp,'apedp.json'),'metrology':(metrology,'metrology.json')}
    out={}
    for k,(fn,p)in F.items():out[k]=fn(load(root/p))
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('bundle',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    d=main(a.bundle);a.output.write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))
