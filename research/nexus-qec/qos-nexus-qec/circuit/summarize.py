"""Campaign-bound consolidation; familywise one-sided bounds over every arm."""
import hashlib,json,math
from pathlib import Path
from scipy.stats import beta,binomtest
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
CID='6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116'
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def read(name):return json.loads((P/name).read_text())
def main():
 c=json.loads((ROOT/'qos-nexus-qec/campaign.json').read_text())
 assert c['problem_id']==CID and digest(c['problem'])==CID
 assert h(ROOT/'qos-r3/qec/receipt.json')=='fe0ff6f362598096bea14152b5df03e1201a746de544caef4224c9b83f91d4c9'
 a=[];p=[];shots=0;rows=[]
 for stage,names in [('initial',['x-panel.json','z-panel.json']),('confirmation',['confirm-x.json','confirm-z.json'])]:
  for n in names:
   for r in read(n)['rows']:
    count=r['counts'];b=r['basis'];d=r['distance'];k=r['shots'];shots+=k
    assert count['standard_failures']==count['standard_only_failure']+count['both_failure'] and count['correlated_failures']==count['correlated_only_failure']+count['both_failure']
    for method in ('standard','correlated'):a.append({'stage':stage,'profile':r['profile'],'basis':b,'distance':d,'method':method,'failures':count[method+'_failures'],'shots':k})
    p.append({'stage':stage,'profile':r['profile'],'basis':b,'distance':d,'comparison':'correlated_vs_standard','baseline_only':count['standard_only_failure'],'candidate_only':count['correlated_only_failure']})
    rows.append({'stage':stage,'basis':b,'distance':d,'profile':r['profile'],'shots':k,'counts':count,'raw_hyperedge_mechanisms':r['dem_analysis']['raw_hyperedge_mechanisms']})
 for b in 'xz':
  r=read(f'order2-{b}.json');shots+=r['shots']
  assert r['gtc_vs_integer_table_disagreements']==0 and r['integer_single_failed']==r['gtc_single_failed_on_supported']==r['gtc_single_unsupported']==0
  assert r['prediction_hashes']['integer_order2']==r['prediction_hashes']['gtc_order2']
  for method,k in r['counts'].items():a.append({'stage':'order2_d3','profile':'gate-idle','basis':b,'distance':3,'method':method,'failures':k,'shots':r['shots']})
  for method,v in r['paired_tests'].items():p.append({'stage':'order2_d3','profile':'gate-idle','basis':b,'distance':3,'comparison':method,'baseline_only':v['baseline_only'],'candidate_only':v['candidate_only']})
  q=read(f'gtc-d5-{b}.json');shots+=q['shots'];count=q['counts']
  for method in ('correlated','gtc_order2'):a.append({'stage':'order2_d5_experimental','profile':'gate-idle','basis':b,'distance':5,'method':method,'failures':count[method],'shots':q['shots']})
  p.append({'stage':'order2_d5_experimental','profile':'gate-idle','basis':b,'distance':5,'comparison':'gtc_vs_correlated','baseline_only':count['correlated_only_failure'],'candidate_only':count['gtc_only_failure']})
 assert len(a)==50 and len(p)==28 and shots==6960000
 alpha=.05/len(a);paired_alpha=.05/len(p)
 for r in a:
  k,n=r['failures'],r['shots'];r['one_sided_upper']=float(beta.ppf(1-alpha,k+1,n-k)) if k<n else 1.
  r['per_memory_upper_lt_0_05_percent']=r['one_sided_upper']<.0005
  r['10M_union_upper_from_sample']=min(1,10_000_000*r['one_sided_upper'])
 for r in p:
  x,y=r['baseline_only'],r['candidate_only'];r['one_sided_pvalue']=float(binomtest(x,x+y,p=.5,alternative='greater').pvalue) if x+y else 1.
  r['familywise_significant_improvement']=x>y and r['one_sided_pvalue']<paired_alpha
 s=read('higher-single.json')['rows'];assert len(s)==8 and all(v['ordinary_failed_single_alternatives']==v['correlated_failed_single_alternatives']==0 for v in s)
 names=['circuit_noise.py','confirm.py','fault_census.py','order2_adapter.py','higher_single.py','gtc_higher.py','summarize.py','test_circuit_noise.py','tests.log','README.md','x-panel.json','z-panel.json','confirm-x.json','confirm-z.json','census-x.json','census-z.json','order2-x.json','order2-z.json','higher-single.json','gtc-d5-x.json','gtc-d5-z.json']
 result={'passed':True,'campaign_id':CID,'campaign_file_sha256':h(ROOT/'qos-nexus-qec/campaign.json'),
 'frozen_R3_receipt_sha256':h(ROOT/'qos-r3/qec/receipt.json'),'frozen_pheno_source_sha256':h(ROOT/'qos-r2/qec/graph_bound.py'),
 'scope':'actual modeled rotated surface memory, independent gate-local categorical depolarization, explicit per-TICK idle, reset/readout flips. No hardware evidence, no generic logical computation or 10M circuit-noise union guarantee.',
 'actual_distinct_shots':shots,'upper_family_alpha':.05,'upper_arm_count':len(a),'upper_alpha_each':alpha,'paired_family_alpha':.05,'paired_tests_count':len(p),'paired_alpha_each':paired_alpha,
 'all_arm_bounds':a,'all_paired_tests':p,'panel_counts':rows,'higher_single_total_alternatives':sum(v['total_categorical_single_alternatives'] for v in s),
 'higher_single_nonzero_signature_alternatives':sum(v['nonzero_signature_single_alternatives'] for v in s),
 'higher_single_direct_injection_lanes':sum(v['direct_injection_lanes'] for v in s),
 'd3_single_alternatives_each_basis':1694,'d3_double_distinct_location_pairs_each_basis':1425871,
 'd3_gtc_exact_integer_prediction_agreement':True,'d3_gtc_all_single_correct':True,'d3_gtc_status_entries':13820+13051,
 '10M_separate_basis_per_block_budget':2.5e-11,'zero_failure_shots_per_basis_required_at_summary_alpha':math.ceil(math.log(alpha)/math.log1p(-2.5e-11)),
 'conclusion':'retain frozen R3 10M phenomenological certificate only within its contract. d5/d7 correlation-aware decoding improves same gate-idle circuit model; d3 GTC order2 improves both decoders and corrects all single faults. d5 GTC exploratory result not significantly better, retain correlated. No circuit-noise 10M promotion.',
 'files':{n:h(P/n) for n in names}}
 (P/'summary.json').write_text(json.dumps(result,sort_keys=True,indent=2));print(h(P/'summary.json'))
if __name__=='__main__':main()
