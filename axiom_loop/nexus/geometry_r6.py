"""R6 exact selected two-direction rank obstruction and joint three-bank
nonlinear marker-order resynthesis on actual R5 GF4096 kernels."""
from __future__ import annotations
import copy,hashlib,json,random,re,subprocess,tempfile,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
try:
 from . import geometry_r5 as r5
 from . import geometry_r4 as r4
 from . import geometry_r3 as r3
 from . import geometry_upgrade as r2
except ImportError:
 import geometry_r5 as r5
 import geometry_r4 as r4
 import geometry_r3 as r3
 import geometry_upgrade as r2
P=Path(__file__).resolve().parent
BASELINE_SHA='143485ad41b9ba1fca40373f3f2b2d2e8bf9c3435201746de8e3913188410036'
def frozen():
 raw=(P/'geometry-r5-baseline.json').read_bytes()
 if hashlib.sha256(raw).hexdigest()!=BASELINE_SHA:raise ValueError('R5 geometry baseline digest')
 return json.loads(raw)
def marker_equivalence(before,after):
 a,rows=r5.bank_signature(before);b,newrows=r5.bank_signature(after)
 return sorted(a)==sorted(b) and rows==newrows
def join_reordered(banks):
 orders=[[a for op,a,b in s if op==1]for s in banks]
 assert orders[0]==orders[1]==orders[2]and sorted(orders[0])==list(range(42))
 pos=[0]*3;g=[]
 def emit(k,e):
  a,b=e[1:];assert e[0]==0
  if k==2:a,b=b,a
  g.append(['CX',k*12+a,k*12+b])
 for t in orders[0]:
  piv=[]
  for k in range(3):
   while banks[k][pos[k]][0]==0:emit(k,banks[k][pos[k]]);pos[k]+=1
   e=banks[k][pos[k]];assert e[0]==1 and e[1]==t;piv.append(k*12+e[2]);pos[k]+=1
  g.append(['CCX',*piv])
 for k in range(3):
  while pos[k]<len(banks[k]):emit(k,banks[k][pos[k]]);pos[k]+=1
 return g,orders[0]
def independent_line_sample(outer,path):
 B=r5.gf4_basis([r5.matrix(a,b)for a,b,c,w in outer]);assert len(B)==14
 # fixed independent Python samples across selected canonical lines/points;
 # every concrete point identity is separately checked by the full C++ filter.
 rng=random.Random(3107352026);sample=set(rng.sample(range(62906),256));line=0;checks=0
 with path.open()as f:
  n=int(f.readline().split()[1]);assert n==20
  for _ in range(n):
   a,b,t,c=map(int,f.readline().split());z,u=r5.gf4_reduce(B,r5.sc(r5.matrix(a,b),c));assert z==0 and u==t;checks+=1
  for head in f:
   _,mask,n,rank,h1,l1,h2,l2,t0,t1=head.split();n=int(n);q1=(int(h1)<<64)|int(l1);q2=(int(h2)<<64)|int(l2);t0=int(t0);t1=int(t1)
   for _ in range(n):
    l=f.readline()
    if line not in sample:continue
    tag,a,b,x,y,c=map(int,l.split());res=r5.sc(q1,a)^r5.sc(q2,b);t=tag^r5.sc(t0,a)^r5.sc(t1,b)
    actual,u=r5.gf4_reduce(B,r5.sc(r5.matrix(x,y),c));assert actual==res and u==t;checks+=1
   line+=1
 assert line==62906
 return dict(independent_python_sampled_lines=len(sample),independent_python_matrix_checks=checks)
def run_study(repos):
 begin=time.monotonic();sources=r2.init(repos);f=frozen();rows=f['rows']
 from axiom_gtc import axiom_ir_ff as gtc
 from apedp_dyn import axiom_ir_certificate as ap
 from scientia_x import omega_ir_field_search as search
 # Fresh independent dirty holdouts frozen before any candidate decisions.
 panels=[]
 for i in range(2):
  rng=random.Random(3107362026+i);s={(rng.randrange(4096),rng.randrange(4096),rng.randrange(4096))for _ in range(2048)}
  assert len(s)==2048;s=sorted(s)+[(1<<i,1<<j,rng.randrange(4096))for i in range(12)for j in range(12)];assert len(s)==len(set(s));panels.append(s)
 output=Path(repos['study_output']);output.mkdir(parents=True,exist_ok=True)
 outer,outer_verify,expand=r4.gf4_seed(search);outer=list(map(r5.norm,outer));outer_verify(outer);assert len(outer)==14
 with tempfile.TemporaryDirectory(prefix='nexus-geometry-r6-')as td:
  w=Path(td)
  names=[('lines','two_direction_r6.cpp'),('filter','two_direction_filter_r6.cpp'),('exact','two_direction_exact_r6.cpp'),('swap','adjacent_swap_r6.cpp'),('depth','depth_walk_r5.cpp')]
  for name,path in names:r5.command(['g++','-O3','-std=c++17','-I',P,P/path,'-o',w/name])
  r5.write_table(output/'outer-seed.txt',outer)
  qlog,qms=r5.command([w/'lines',output/'outer-seed.txt',output/'two-lines.txt',5]);(output/'two-lines.log').write_text(qlog)
  flog,fms=r5.command([w/'filter',output/'outer-seed.txt',output/'two-lines.txt',output/'two-passing.txt']);(output/'two-filter.log').write_text(flog)
  elog,ems=r5.command([w/'exact',output/'outer-seed.txt',output/'two-passing.txt',output/'two-rank13-candidates.txt',13]);(output/'two-exact13.log').write_text(elog)
  q=r5.int_stats(qlog,'point_count');fil=r5.int_stats(flog,'processed')
  ex=r5.int_stats(elog,'lines');assert q['selected_classes']==358 and q['actual_class_pairs']==63903 and q['canonical_lines']==62906 and q['noncanonical_pairs']==997
  assert fil['processed']==q['canonical_lines']and fil['full_projection_positive']==5 and fil['no_internal_feasible']+fil['full_projection_negative']==62901
  assert ex['lines']==5 and ex['found']==0 and ex['full_rank_closures']==0 and output.joinpath('two-rank13-candidates.txt').stat().st_size==0
  controls=independent_line_sample(outer,output/'two-lines.txt')
  # Frozen baseline and actual joint adjacent-swap optimization.
  native=[]
  for row in rows:
   i=row['label'];old=row['payload'];ts=old['terms'];r4.exact_admit(old,ts,old['gates'],gtc,ap);assert r2.resources(old['gates'])==row['resources']
   banks=r5.split_banks(old['gates'])
   for k in range(3):r5.write_table(output/f'swap-in-{i}-{k}.txt',banks[k])
   inputs=[output/f'swap-in-{i}-{k}.txt'for k in range(3)];outs=[output/f'swap-out-{i}-{k}.txt'for k in range(3)]
   lg,ms=r5.command([w/'swap',*inputs,*outs,8,1]);(output/f'swap-{i}.log').write_text(lg)
   newbanks=[r5.read_table(p)for p in outs];assert all(marker_equivalence(a,b)for a,b in zip(banks,newbanks))
   g,order=join_reordered(newbanks);assert r2.symbolic(g)==r2.expected_anf(old['source_tensor']);g,sch=r3.commute_schedule(g,202612312666+i,384)
   path=output/f'depth-in-{i}.txt';dest=output/f'depth-out-{i}.txt';r5.write_table(path,r5.encode_gates(g))
   dlog,dms=r5.command([w/'depth',path,dest,500000,202612312777+i*10]);(output/f'depth-{i}.log').write_text(dlog)
   newg=r5.decode_gates(r5.read_table(dest));assert sorted(g)==sorted(newg)and r2.symbolic(newg)==r2.expected_anf(old['source_tensor'])
   p,proof=r4.exact_admit(old,ts,newg,gtc,ap)
   native.append(dict(label=i,gates=newg,resources=r2.resources(newg),marker_order=order,marker_signature_exact=True,swap=dict(ms=ms,stats=r5.int_stats(lg,'initial'),log=lg.splitlines()),schedule=sch,depth=dict(ms=dms,stats=r5.int_stats(dlog,'initial_depth'),log=dlog.splitlines())))
 result=[]
 for row,new in zip(rows,native):
  i=row['label'];old=row['payload'];res=row['resources'];rr=new['resources']
  admitted=all(rr[k]<=res[k]for k in ('cx','ccx','width','scratch','wire_dependency_depth'));g=new['gates']if admitted else old['gates'];best=rr if admitted else res
  p,proof=r4.exact_admit(old,old['terms'],g,gtc,ap);target=r2.expected_anf(old['source_tensor'])
  errors=sum(r2.literal(g,a|(b<<12)|(t<<24))!=((a|(b<<12)|(t<<24))^(r2.mul(r2.lin(old['field']['left_to_poly'],a),b)<<24))for a,b,t in panels[i])
  omitted=sum(r2.symbolic(g[:j]+g[j+1:])!=target for j in range(len(g)))
  wrong=[([q[0],q[2],q[1]]if q[0]=='CX'and q[1]>=24 and q[2]>=24 else q)for q in g]
  phase=copy.deepcopy(p);phase['gates'].append(['CZ',0,1]);phase['resources']=gtc.gate_resources(phase['gates'],36)
  badphase=r2.refuse(lambda:ap.verify_ff(phase));wrongdual=r2.symbolic(wrong)!=target
  good=errors==0 and omitted==len(g)and badphase and wrongdual
  result.append(dict(label=i,r5_resources=res,r6_resources=best,selected_policy='joint-marker-neutral-lookahead'if admitted else 'r5-fallback',strict_improvement=best!=res,passed=good,
   fresh_holdout_pairs=len(panels[i]),holdout_commitment=r2.digest(panels[i]),mismatches=errors,all_gate_omissions_rejected=omitted,omission_total=len(g),wrong_dual_refused=wrongdual,phase_tamper_refused=badphase,exact_anf_assignments_analytically_certified=2**36,
   best_payload=r2.jsonable(p),independent_ff_receipt=r2.jsonable(proof),native_candidate={k:v for k,v in new.items()if k!='gates'}|{'admissible':admitted}))
 out=dict(passed=all(r['passed']for r in result),scope='Exact bounded two-direction outer GF4 rank obstruction for all complete lines generated by residual classes of size>=5; new joint adjacent nonlinear order resynthesis with neutral lookahead on actual R5 kernels; no global optimum, CCX reduction, complete decoder or physical superiority claim.',
  sources=sources,r5_baseline_sha256=BASELINE_SHA,r5_evidence_id=f['r5_evidence_id'],r5_study_sha256=f['r5_study_sha256'],
  outer_rank=dict(outer_terms=len(outer),independently_verified_outer_basis_pairs=36,line_partition=q,filter=fil,exact_survivor_search=ex,independent_controls=controls,
  line_catalog_sha256=hashlib.sha256((output/'two-lines.txt').read_bytes()).hexdigest(),line_catalog_relative_path='two-lines.txt',
  scoped_minimum_rank=14,scope='No rank<=13 in the 62,906 complete two-direction extensions arising from all unordered pairs of 358 residual classes with size>=5. No claim for any unselected line or unrestricted rank.',line_ms=qms,filter_ms=fms,exact_ms=ems),
  actual_class_pairs=q['actual_class_pairs'],actual_canonical_lines=q['canonical_lines'],actual_internal_projection_checks=fil['internal_projection_checks'],actual_survivor_independent_bases=ex['independent_bases'],
  actual_joint_marker_proposals=sum(z['swap']['stats']['joint_proposals']for z in native),actual_joint_window_queries=sum(z['swap']['stats']['window_trials']for z in native),actual_joint_window_nodes=sum(z['swap']['stats']['visited_nodes']for z in native),
  actual_neutral_successors=sum(z['swap']['stats']['neutral_trials']for z in native),actual_neutral_window_queries=sum(z['swap']['stats']['neutral_window_queries']for z in native),actual_neutral_window_nodes=sum(z['swap']['stats']['neutral_window_states']for z in native),
  actual_depth_search_trials=sum(z['depth']['stats']['trials']for z in native),rows=result,elapsed_ms=round((time.monotonic()-begin)*1000))
 (output/'geometry-r6-result.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n')
 return out
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--repo-root',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
 repos={k:str((a.repo_root/k).resolve())for k in r2.PINS};repos['study_output']=str(a.output.resolve());r=run_study(repos)
 print([(x['label'],x['r5_resources'],x['r6_resources'],x['selected_policy'],x['mismatches'],x['all_gate_omissions_rejected'])for x in r['rows']]);print({k:v for k,v in r.items()if k.startswith('actual_')or k in ('passed','elapsed_ms')});assert r['passed']
