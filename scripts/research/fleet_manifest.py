"""Generate a typed five-repository manifest from the actual receipt artifacts."""
import argparse,hashlib,json,gzip
from pathlib import Path
from axiom_fleet_audit import audit
from fleet_receipt_adapters import main as adapt
def generate(root,heads):
    def ref(a,p):return {'artifact':a,'pointer':p}
    def eq(n,a,b):return dict(name=n,left=a,right=b,op='eq')
    def lit(x):return {'literal':x}
    def metric(n,u,b,a,d='min',primary=False,preserve=True):return dict(name=n,unit=u,before=b,after=a,direction=d,primary=primary,preserve=preserve)
    def artifact(p):
        q=root/p;return dict(path=p,sha256=hashlib.sha256(q.read_bytes()).hexdigest(),bytes=q.stat().st_size,kind='json')
    artifacts={k:artifact(p)for k,p in {'gtc':'gtc.json','scientia':'scientia.json.gz','loop':'loop.json','apedp':'apedp.json','metrology':'metrology.json','adapter':'adapter-audit.json'}.items()}
    def r(a,p):return ref(a,p)
    def row(k,repo,baseline,scope,stop,lim,outcome,metrics,checks):
        return dict(repo=repo,baseline_identity=baseline,verified_candidate_identity=heads[k],scope=scope,stopping_rule=stop,limitations=lim,outcome=outcome,artifacts={k:artifacts[k],'adapter':artifacts['adapter']},metrics=metrics,checks=checks+[eq('independent receipt-chain audit',r('adapter','/'+k+'/passed'),lit(True))])
    gd=json.load(open(root/'gtc.json'));sd=json.load(gzip.open(root/'scientia.json.gz','rt'));ld=json.load(open(root/'loop.json'));ad=json.load(open(root/'apedp.json'));md=json.load(open(root/'metrology.json'))
    rows=[]
    rows.append(row('gtc','psalmprax/axiom-gtc',gd['baseline_identity'],gd['context'],gd['plateau_criterion'],gd['limitations'],'retained',[
       metric('runtime-mask projector rank','CCX',r('gtc','/baseline_rank'),r('gtc','/candidate_rank'),primary=True),
       metric('complete generic extraction','CCX',r('gtc','/exact_full_extraction/total/CCX'),r('gtc','/candidate_full_extraction/total/CCX')),
       metric('generic extraction width','qubits',r('gtc','/exact_full_extraction/width'),r('gtc','/candidate_full_extraction/width'))],
       [eq('candidate not promoted',r('gtc','/accepted'),lit(False)),eq('fixed-span plateau',r('gtc','/refinement/12/plateau'),lit(True)),eq('phase errors',r('gtc','/candidate_full_extraction/phase_errors'),lit(0)),eq('restoration errors',r('gtc','/candidate_full_extraction/restoration_errors'),lit(0)),eq('matched full-weight cases',r('gtc','/full_weight_cases'),lit(16))]))
    rows.append(row('scientia','psalmprax/non-neural-program-search',sd['r28_incumbent_sha256'],'280 archived B64 occurrences with R28 incumbent and independent exact bit-vector semantics','All 189 structural groups exhausted declared finite strict-neighbour family.',' '.join(sd['limitations']),'improved',[
       metric('archived occurrence instruction total','instructions',r('scientia','/summary/occurrence_before'),r('scientia','/summary/occurrence_after'),primary=True),
       metric('distinct structural instruction total','instructions',r('scientia','/summary/distinct_before'),r('scientia','/summary/distinct_after'))],
       [eq('all groups reached plateau',r('scientia','/summary/plateau_groups'),r('scientia','/summary/distinct_groups')),eq('Bitwuzla complement control',r('scientia','/negative_control/bitwuzla/status'),lit('sat')),eq('cvc5 complement control',r('scientia','/negative_control/cvc5/status'),lit('sat')),eq('independent verified admissions',r('adapter','/scientia/accepted'),r('scientia','/summary/accepted_rounds'))]))
    rows.append(row('loop','psalmprax/axiom-loop',ld['identity']['baseline_commit'],'Exact classical sequential-probe planner; validation-selected, untouched length-five holdout',ld['plateau_criterion'],' '.join(ld['limitations']),'improved',[
       metric('untouched holdout candidate evaluations','evaluations',r('adapter','/loop/before'),r('adapter','/loop/after'),primary=True),
       metric('frozen validation executions','evaluations',r('loop','/baseline/validation/executions'),r('loop','/rounds/2/validation/executions'))],
       [eq('selection frozen before holdout',r('loop','/selection_frozen'),lit(True)),eq('heldout policy zero mismatch seed 1',r('loop','/holdout/0/selected/mismatches'),lit(0)),eq('heldout policy zero mismatch seed 2',r('loop','/holdout/1/selected/mismatches'),lit(0)),eq('independently judged correct answers',r('adapter','/loop/answers'),lit(6088)),eq('holdout cases',r('adapter','/loop/cases'),lit(6144))]))
    rows.append(row('apedp','psalmprax/science',ad['baseline_identity'],'247 archived mathematical expressions, exact real/domain-preserving compression',ad['plateau_criterion'],' '.join(ad['limitations']),'improved',[
       metric('like-for-like shared expression DAG cost','operations',r('apedp','/summary/baseline_dag_ops'),r('apedp','/summary/final_dag_ops'),primary=True),
       metric('like-for-like unshared expression tree cost','operations',r('apedp','/summary/baseline_tree_ops'),r('apedp','/summary/final_tree_ops'))],
       [eq('exact equivalent cases',r('apedp','/summary/exact_equivalent'),r('apedp','/summary/cases')),eq('finite plateaus',r('apedp','/summary/plateaux'),r('apedp','/summary/cases')),eq('coefficient tamper rejects',r('apedp','/summary/negative_coefficient_rejections'),r('apedp','/summary/cases')),eq('domain hole rejects',r('apedp','/summary/negative_domain_rejections'),r('apedp','/summary/cases')),eq('floating domain discrepancies',r('apedp','/summary/float_domain_disagreements'),lit(0)),eq('high precision domain discrepancies',r('apedp','/summary/high_domain_disagreements'),lit(0))]))
    rows.append(row('metrology','psalmprax/mag-grav',md['baseline_commit'],md['scope'],'146 inconsistent models reached finite declared certificate-neighbourhood plateau.',' '.join(md['limitations']),'improved',[
       metric('ordinary 2D reference replay arithmetic','products',r('metrology','/cohorts/general_2d/work_before'),r('metrology','/cohorts/general_2d/work_after'),primary=True),
       metric('directed dense stress replay arithmetic','products',r('metrology','/cohorts/directed_dense/work_before'),r('metrology','/cohorts/directed_dense/work_after')),
       metric('large sparse reference replay arithmetic','products',r('metrology','/cohorts/sparse_large/work_before'),r('metrology','/cohorts/sparse_large/work_after'))],
       [eq('all 264 decisions and tamper controls independently checked',r('adapter','/metrology/cases'),lit(264)),eq('all inconsistent plateaus',r('adapter','/metrology/plateaus'),lit(146)),eq('ordinary reference forgery rejects',r('metrology','/cohorts/general_2d/forgeries_rejected'),r('metrology','/cohorts/general_2d/cases')),eq('dense forgery rejects',r('metrology','/cohorts/directed_dense/forgeries_rejected'),r('metrology','/cohorts/directed_dense/cases')),eq('sparse forgery rejects',r('metrology','/cohorts/sparse_large/forgeries_rejected'),r('metrology','/cohorts/sparse_large/cases'))]))
    return dict(schema='axiom-fleet/v1',projects=rows)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('bundle',type=Path);p.add_argument('heads',type=Path);a=p.parse_args()
    d=adapt(a.bundle);(a.bundle/'adapter-audit.json').write_text(json.dumps(d,indent=2)+'\n')
    m=generate(a.bundle,json.load(open(a.heads)));path=a.bundle/'manifest.json';path.write_text(json.dumps(m,indent=2)+'\n')
    result=audit(a.bundle,path);(a.bundle/'fleet-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
