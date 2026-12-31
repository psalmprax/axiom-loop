"""AXIOM-NEXUS R4 structural rank investigation and chart transfer.

Local fixed-span and block-rank lower bounds are rigorous; the broad exterior
binary and outer GF4 walks are bounded negative evidence, not global minima.
Exact local circuit admission uses R3 independent ANF/APEDP verification.
"""
from __future__ import annotations
import collections,copy,hashlib,heapq,itertools,json,random,re,subprocess,sys,tempfile,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
P=Path(__file__).resolve().parent
try:
 from . import geometry_r3 as r3
 from . import geometry_upgrade as r2
except ImportError:
 import geometry_r3 as r3
 import geometry_upgrade as r2
BASELINE_SHA='88858086965f0ce1e75b5f7f72791e9fcddecd191403e44ea3cef6af444603e0'
def frozen():
 raw=(P/'geometry-r3-baseline.json').read_bytes()
 if hashlib.sha256(raw).hexdigest()!=BASELINE_SHA:raise ValueError('R3 baseline digest')
 return json.loads(raw)
def binary_basis(vs):
 B={}
 for i,v in enumerate(vs):
  t=1<<i
  while v:
   p=v.bit_length()-1
   if p not in B:B[p]=(v,t);break
   x,y=B[p];v^=x;t^=y
 return B
def reduce(B,v):
 t=0
 for p,(x,y) in sorted(B.items(),reverse=True):
  if v>>p&1:v^=x;t^=y
 return v,t
def matrix(a,b):return sum(b<<(12*i)for i in range(12)if a>>i&1)
def literal_tensor(ts):
 M=[[0]*12 for _ in range(12)]
 for a,b,c in ts:
  assert 0<a<4096 and 0<b<4096 and 0<c<4096
  for i in range(12):
   if a>>i&1:
    for j in range(12):
     if b>>j&1:M[i][j]^=c
 return M

def rank1_span(terms,mode):
 a,b,c=mode;B=binary_basis([matrix(t[a],t[b])for t in terms]);n=len(terms)
 assert len(B)==n
 pts=[];dims=collections.Counter()
 # Every nonzero first factor is unique over GF(2). For each x, solve the
 # linear kernel b -> (x tensor b) mod W, not just 12 sampled b vectors.
 for x in range(1,4096):
  residual=[reduce(B,matrix(x,1<<i))[0]for i in range(12)]
  R={};K=[]
  for i,v in enumerate(residual):
   t=1<<i
   while v:
    p=v.bit_length()-1
    if p not in R:R[p]=(v,t);break
    y,u=R[p];v^=y;t^=u
   if not v:K.append(t)
  S=[0]
  for k in K:S+=[v^k for v in S]
  dims[len(K)]+=1
  for y in S[1:]:
   r,t=reduce(B,matrix(x,y));assert not r and t;pts.append([x,y,t])
 assert len(set((x,y)for x,y,t in pts))==len(pts)
 assert {t for x,y,t in pts if t.bit_count()==1}=={1<<i for i in range(n)}
 mixed=[p for p in pts if p[2].bit_count()>1];groups=[];subset_checks=0
 if mixed:
  # Extra point supports are disjoint. W splits as direct sum of these
  # blocks, plus singleton basis points. Exact subset span test in each
  # block proves how many rank-one points must be used.
  seen=set()
  for x,y,m in mixed:
   ids=[i for i in range(n)if m>>i&1];assert not seen.intersection(ids);seen.update(ids)
   labels=[terms[i][c]for i in ids];assert all(labels)and len(set(labels))==len(ids)
   k=len(ids);choices=[1<<i for i in range(k)]+[(1<<k)-1];M=[sum(((v>>j)&1)<<i for i,v in enumerate(labels))for j in range(12)]
   min_size=k;num_min=0
   for mask in range(1<<(k+1)):
    bb=binary_basis([v for i,v in enumerate(choices)if mask>>i&1]);accept=all(not reduce(bb,p)[0]for p in M);subset_checks+=1
    if accept:
     size=mask.bit_count()
     if size<min_size:min_size=size;num_min=0
     if size==min_size:num_min+=1
   assert min_size==k and num_min==k+1
   groups.append(dict(indices=ids,extra=[x,y],output_factors=labels,minimum_rank1_points=min_size,exact_minimum_subsets=num_min))
  minimum=sum(g['minimum_rank1_points']for g in groups)+(n-len(seen))
 else:
  assert all(t[c]for t in terms);minimum=n
 assert minimum==n
 return dict(mode=list(mode),span_dimension=n,actual_first_factor_kernels=4095,actual_quotient_basis_reductions=4095*12,analytic_rank_one_inputs=4095**2,rank_one_points=len(pts),kernel_dimensions=dict(sorted((str(k),v)for k,v in dims.items())),
    extra_points=groups,exact_block_subset_checks=subset_checks,minimum_rank_within_fixed_pair_span=minimum)

def coeff(B,v):
 n=len(B);bb=binary_basis(B);z,t=reduce(bb,v);assert not z and len(bb)==n;return t
def independent_basis(vs):
 out=[];bb={}
 for v in vs:
  if reduce(bb,v)[0]:out.append(v);bb=binary_basis(out)
 return out
def local_block_bound(terms,d):
 k=len(terms);B=[independent_basis([t[i]for t in terms])for i in range(3)];assert [len(x)for x in B]==[d]*3
 cs=[[coeff(B[i],t[i])for i in range(3)]for t in terms];ranks=[]
 for X in range(1,1<<d):
  M=[0]*d
  for a,b,c in cs:
   if (a&X).bit_count()%2:
    for i in range(d):
     if b>>i&1:M[i]^=c
  ranks.append(len(binary_basis(M)))
 assert all(v==d for v in ranks)
 bound=sum((d+(1<<i)-1)//(1<<i)for i in range(d));assert bound==k
 return dict(dimension=d,term_count=k,nonzero_slices_checked=len(ranks),slice_ranks=ranks,griesmer_rank_lower_bound=bound)
def transfer_terms(terms,src,dst):
 c=[coeff(src['field']['left_to_poly'],v)for v in dst['field']['left_to_poly']]
 return [[sum(((a&v).bit_count()%2)<<i for i,v in enumerate(c)),b,z]for a,b,z in terms]
def weight(terms):return sum(x.bit_count()for t in terms for x in t)
def structural_family(base,groups):
 src=base[0]['payload'];opts=[]
 for group in groups:
  ids=group['indices'];a,b=group['extra'];raw=[src['terms'][i]for i in ids];out=[]
  for idx in [-1,*range(len(ids))]:
   t=copy.deepcopy(raw)
   if idx>=0:
    c=t[idx][2]
    for i in range(len(t)):
     if i!=idx:t[i][2]^=c
    t[idx]=[a,b,c]
   assert literal_tensor(t)==literal_tensor(raw)
   out.append(t)
  opts.append(out)
 assert len(opts)==7 and all(len(x)==7 for x in opts)
 # Complete distinct labels for this direct-product exchange family;
 # score each label in both charts, independent of circuit holdouts.
 W=[]
 for row in base:
  W.append([[weight(transfer_terms(t,src,row['payload']))for t in g]for g in opts])
 best=[[],[]];n=0
 for label in itertools.product(range(7),repeat=7):
  n+=1
  for k in range(2):
   score=sum(W[k][i][v]for i,v in enumerate(label))
   item=(-score,tuple(-v for v in label))
   if len(best[k])<4:heapq.heappush(best[k],item)
   elif item>best[k][0]:heapq.heapreplace(best[k],item)
 assert n==7**7
 selections=[]
 for k in range(2):
  rows=[]
  for j,(neg,labneg) in enumerate(sorted(best[k],reverse=True)):
   label=tuple(-v for v in labneg);t=[x for i,v in enumerate(label)for x in opts[i][v]]
   t=transfer_terms(t,src,base[k]['payload'])
   assert weight(t)==-neg and literal_tensor(t)==base[k]['payload']['source_tensor']
   rows.append(dict(label=list(label),weight=-neg,terms=t))
  selections.append(rows)
 return dict(complete_labels_scored=n,distinct_label_family_size=n,chart_scores_executed=n*2,block_option_tensor_checks=49,selections=selections)

def gf4_seed(search):
 q=next(search.gf4_candidates(generators=1));root,w=q['root'],q['w'];qs=q['quadratics'];I=search.gf4_crt(qs)
 emb=(1,root);cols=tuple(search.mul(c,search.power(w,i,search.MOD),search.MOD)for i in range(6)for c in emb);iv=search.invert_binary(cols);assert iv
 lift=[search.horner([search.apply(emb,I[i][j])for i in range(11)],w,search.MOD)for j in range(11)];L=[search.apply(iv,x)for x in lift]
 def pack(cs):return sum(c<<(2*i)for i,c in enumerate(cs))
 def scale(a,c):return pack([search.mul(a>>(2*i)&3,c,search.GF4)for i in range(6)])
 T=[]
 for a in range(4):v=pack([search.power(a,i,search.GF4)for i in range(6)]);T.append([v,v,L[a],1])
 T.append([1<<10,1<<10,L[4],1])
 for j,(a,b) in enumerate(qs):
  rs=[search.poly_remainder([0]*i+[1],a,b)for i in range(6)];r0=pack([x[0]for x in rs]);r1=pack([x[1]for x in rs]);lo,hi=L[5+2*j:7+2*j]
  T.extend([[r0,r0,lo^hi,1],[r0^r1,r0^r1,hi,1],[r1,r1,scale(lo,b)^scale(hi,a^1),1]])
 def verify(ts):
  for i in range(6):
   for j in range(6):
    r=0
    for a,b,c,q in ts:r^=scale(c,search.mul(search.mul(a>>(2*i)&3,b>>(2*j)&3,search.GF4),q,search.GF4))
    assert search.apply(cols,r)==search.mul(cols[2*i],cols[2*j],search.MOD)
 def expand(ts,dst):
  # GF4 bilinear product decomposed into exactly three binary products.
  result=[]
  for a,b,c,q in ts:
   av=[];bv=[]
   for xyz in dst['field']['left_to_poly']:
    v=search.apply(iv,xyz);av.append(search.xor(search.mul(a>>(2*i)&3,v>>(2*i)&3,search.GF4)for i in range(6)))
   for j in range(12):
    v=search.apply(iv,1<<j);bv.append(search.xor(search.mul(b>>(2*i)&3,v>>(2*i)&3,search.GF4)for i in range(6)))
   for l,r,o in search.GF4_TERMS:
    lm=sum(((l&v).bit_count()&1)<<i for i,v in enumerate(av));rm=sum(((r&v).bit_count()&1)<<i for i,v in enumerate(bv))
    result.append([lm,rm,search.apply(cols,scale(c,search.mul(q,o,search.GF4)))])
  assert literal_tensor(result)==dst['source_tensor'];return result
 verify(T)
 return T,verify,expand

def rebase_conjugation_once(gs):
 for i,A in enumerate(gs):
  if A[0]!='CX':continue
  non=[]
  for k in range(i+1,len(gs)):
   B=gs[k]
   if B==A:
    if len(non)==1:
     q=non[0];b=gs[q]
     if b[0]=='CX' and ((A[2]==b[1])!=(A[1]==b[2])):
      c=['CX',A[1],b[2]]if A[2]==b[1] else ['CX',b[1],A[2]]
      for bc in ([b,c],[c,b]):
       new=gs[:i]+gs[i+1:q]+bc+gs[q+1:k]+gs[k+1:]
       assert r2.symbolic(new)==r2.symbolic(gs);yield new
    break
   if not r3.commute(A,B):non.append(k)
   if len(non)>1:break
def conjugation_portfolio(base):
 queue=[base];seen=set();best=base;trial=0
 while queue and trial<20:
  gs=queue.pop(0)
  for v in rebase_conjugation_once(gs):
   h=r2.digest(v)
   if h in seen:continue
   seen.add(h);trial+=1
   v,info=r3.commute_schedule(v,202612312000+trial,480)
   x,y=r2.resources(v),r2.resources(best)
   if x['wire_dependency_depth']<=r2.resources(base)['wire_dependency_depth'] and (x['cx'],x['wire_dependency_depth'])<(y['cx'],y['wire_dependency_depth']):best=v
   queue.append(v)
 return best,dict(candidate_rewrites=trial,schedules_executed=trial*480)

def load_terms(path):return [list(map(int,l.split()))for l in path.read_text().splitlines() if l.strip()]
def write_terms(path,terms,order=False):
 path.write_text('\n'.join(' '.join(map(str,t))for t in terms)+'\n'+(' '.join(map(str,range(len(terms))))+'\n'if order else ''))
def parse_walk_log(path):
 log=path.read_text().splitlines();line=next(x for x in log if x.startswith('final rank '));parts=line.split();return {parts[i]:int(parts[i+1])for i in range(1,len(parts)-2,2)}
def exact_admit(old,terms,gates,gtc,ap):
 p=copy.deepcopy(old);p['terms']=terms;p['gates']=gates;p['resources']=gtc.gate_resources(gates,36)
 proof=ap.verify_ff(p);assert proof['status']=='EXACT_FF_ISOTOPY_TENSOR_AND_UNITARY'
 assert r2.symbolic(gates)==r2.expected_anf(old['source_tensor'])
 return p,proof
def run_command(args):
 t=time.monotonic();z=subprocess.run([str(x)for x in args],check=True,capture_output=True,text=True);return z.stdout,round((time.monotonic()-t)*1000)

def run_study(repos,*,binary_trials=3000000,outer_trials=2500000,native_trials=40000,workers=6):
 begin=time.monotonic();sources=r2.init(repos);f=frozen();base=f['rows']
 from axiom_gtc import axiom_ir_ff as gtc
 from apedp_dyn import axiom_ir_certificate as ap
 from apedp_dyn import omega_field_isotopy_certificate as tensor_check
 from scientia_x import omega_ir_field_search as search
 # Freeze fresh holdout before compiler selection.
 panels=[]
 for k in range(2):
  rng=random.Random(3107332026+k);sample={(rng.randrange(4096),rng.randrange(4096),rng.randrange(4096))for _ in range(2048)}
  assert len(sample)==2048;sample=sorted(sample)+[(1<<i,1<<j,rng.randrange(4096))for i in range(12)for j in range(12)];assert len(set(sample))==len(sample);panels.append(sample)
 bounds=[]
 for row in base:
  p=row['payload'];ts=p['terms'];assert literal_tensor(ts)==p['source_tensor'];exact_admit(p,ts,p['gates'],gtc,ap)
  proposed=next(search.candidates(generators=1)if row['label']==0 else search.gf4_candidates(generators=1));cols=p['field']['left_to_poly'];assert [[sum(r2.dot(a,v)<<i for i,v in enumerate(cols)),b,z]for a,b,z in proposed['terms']]==ts
  rs=[rank1_span(ts,mode)for mode in [(0,1,2),(0,2,1),(1,2,0)]]
  d=3 if row['label']==0 else 2;k=6 if d==3 else 3;blocks=[local_block_bound(ts[i:i+k],d)for i in range(0,42,k)]
  bounds.append(dict(label=row['label'],fixed_pair_span_bounds=rs,isolated_tower_blocks=blocks))
 groups=bounds[0]['fixed_pair_span_bounds'][0]['extra_points'];family=structural_family(base,groups)
 outer,outer_verify,expand=gf4_seed(search);assert expand(outer,base[1]['payload'])==base[1]['payload']['terms']
 with tempfile.TemporaryDirectory(prefix='nexus-geometry-r4-')as td:
  w=Path(td)
  for name,path in [('binary',P/'rank_walk_r4.cpp'),('outer',P/'outer_rank_r4.cpp'),('stage',Path(repos['axiom-loop'])/r2.STAGE_OPT),('tree',P/'tree_search.cpp')]:run_command(['g++','-O3','-std=c++17',path,'-o',w/name])
  for i,row in enumerate(base):write_terms(w/f'binary-input-{i}.txt',row['payload']['terms'])
  write_terms(w/'outer-input.txt',outer)
  def binary_case(t):
   i,j=t;name=f'binary-{i}-{j}';log,ms=run_command([w/'binary',w/f'binary-input-{i}.txt',w/(name+'.txt'),binary_trials,44+j*2,202612311950+i*10+j,j%2]);(w/(name+'.log')).write_text(log)
   ts=load_terms(w/(name+'.txt'));assert literal_tensor(ts)==base[i]['payload']['source_tensor'];rec=parse_walk_log(w/(name+'.log'))
   return dict(label=i,search=j,cap=44+j*2,ms=ms,terms=ts,log=log.splitlines(),stats=rec)
  def outer_case(i):
   name=f'outer-{i}';log,ms=run_command([w/'outer',w/'outer-input.txt',w/(name+'.txt'),outer_trials,15+i%3,202612312111+i,i%2]);(w/(name+'.log')).write_text(log)
   ts=load_terms(w/(name+'.txt'));outer_verify(ts);rec=parse_walk_log(w/(name+'.log'));return dict(search=i,cap=15+i%3,ms=ms,terms=ts,log=log.splitlines(),stats=rec)
  with ThreadPoolExecutor(max_workers=workers)as pool:
   binary=list(pool.map(binary_case,[(i,j)for i in range(2)for j in range(3)]))
   outer_walk=list(pool.map(outer_case,range(6)))
  # Candidate source families kept distinct. Selection only by weight proxy
  # for compiler effort; final admission uses actual count/depth and proof.
  cases=[]
  for i,row in enumerate(base):
   ts=row['payload']['terms']
   for j,a in enumerate(family['selections'][i][:2]):cases.append((i,f'family-{j}',a['terms']))
   for j,a in enumerate(sorted([z for z in binary if z['label']==i],key=lambda z:(len(z['terms']),weight(z['terms']),z['search']))[:2]):cases.append((i,f'binary-{j}',a['terms']))
   lower=[z for z in outer_walk if len(z['terms'])<14]
   if lower:
    ts=expand(min(lower,key=lambda z:(len(z['terms']),z['search']))['terms'],row['payload']);cases.append((i,'outer-reduced',ts))
   if i==1:cases.append((i,'gf8-chart-transfer',transfer_terms(base[0]['payload']['terms'],base[0]['payload'],row['payload'])))
  def compile_case(t):
   i,name,ts=t;old=base[i]['payload'];tensor_check.verify_terms(old['source_tensor'],ts)
   if len(ts)!=42:
    # Old variable-rank GTC compiler can verify a reduced-rank discovery;
    # rank-42 optimized C++ compiler must never misinterpret a shorter list.
    p=gtc.multiply_xor(old['field'],old['source_tensor'],policy='greedy',seed=931,terms=ts)
    p,proof=exact_admit(old,ts,p['gates'],gtc,ap)
    return dict(label=i,policy=name,terms=ts,gates=p['gates'],resources=r2.resources(p['gates']),actual_compiler_trials=0)
   path=w/f'candidate-{i}-{name}';write_terms(path.with_suffix('.txt'),ts,order=True)
   slog,sms=run_command([w/'stage',path.with_suffix('.txt'),path.with_suffix('.seed'),5000])
   tlog,tms=run_command([w/'tree',path.with_suffix('.txt'),path.with_suffix('.seed'),path.with_suffix('.plan'),native_trials,202612312230+i*100+sum(name.encode())])
   plan=r3.parse_tree(path.with_suffix('.plan'));g=r3.emit_tree(ts,plan);p,proof=exact_admit(old,ts,g,gtc,ap)
   g,sch=r3.commute_schedule(g,202612312330+i*100+sum(name.encode()),96);p,proof=exact_admit(old,ts,g,gtc,ap)
   return dict(label=i,policy=name,terms=ts,gates=g,resources=r2.resources(g),actual_compiler_trials=5000+native_trials,stage_ms=sms,tree_ms=tms,schedule=sch)
  with ThreadPoolExecutor(max_workers=workers)as pool:compiled=list(pool.map(compile_case,cases))
 rows=[]
 for i,row in enumerate(base):
  old=row['payload'];res=row['resources'];gs,conj=conjugation_portfolio(old['gates']);exact_admit(old,old['terms'],gs,gtc,ap)
  pool=[dict(label=i,policy='r3-fallback',terms=old['terms'],gates=old['gates'],resources=res,actual_compiler_trials=0),dict(label=i,policy='r4-conjugation',terms=old['terms'],gates=gs,resources=r2.resources(gs),actual_compiler_trials=0,schedule=conj)]+[z for z in compiled if z['label']==i]
  admissible=[c for c in pool if all(c['resources'][k]<=res[k]for k in ('cx','ccx','width','scratch','wire_dependency_depth'))]
  best=min(admissible,key=lambda z:(z['resources']['ccx'],z['resources']['cx'],z['resources']['wire_dependency_depth'],z['policy']))
  gates=best['gates'];terms=best['terms'];p,proof=exact_admit(old,terms,gates,gtc,ap);target=r2.expected_anf(old['source_tensor'])
  errors=sum(r2.literal(gates,a|(b<<12)|(t<<24))!=((a|(b<<12)|(t<<24))^(r2.mul(r2.lin(old['field']['left_to_poly'],a),b)<<24))for a,b,t in panels[i])
  omitted=sum(r2.symbolic(gates[:j]+gates[j+1:])!=target for j in range(len(gates)))
  wrong=[([q[0],q[2],q[1]]if q[0]=='CX'and q[1]>=24 and q[2]>=24 else q)for q in gates]
  bad=copy.deepcopy(p);bad['gates'].append(['CZ',0,1]);bad['resources']=gtc.gate_resources(bad['gates'],36);phase=r2.refuse(lambda:ap.verify_ff(bad))
  good=errors==0 and omitted==len(gates)and r2.symbolic(wrong)!=target and phase
  rows.append(dict(label=i,r3_resources=res,r4_resources=best['resources'],selected_policy=best['policy'],strict_improvement=best['resources']!=res,passed=good,
   fresh_holdout_pairs=len(panels[i]),holdout_commitment=r2.digest(panels[i]),mismatches=errors,all_gate_omissions_rejected=omitted,omission_total=len(gates),wrong_dual_refused=r2.symbolic(wrong)!=target,phase_tamper_refused=phase,
   exact_anf_assignments_analytically_certified=2**36,best_payload=r2.jsonable(p),independent_ff_receipt=r2.jsonable(proof),
   portfolio=[{k:v for k,v in z.items()if k not in ('gates',)}|{'admissible':z in admissible}for z in pool]))
 return dict(passed=all(r['passed']for r in rows),scope='Exact local rank obstructions, bounded binary and GF4 rank-changing walks, chart exchange family and native parity-frame component Pareto search. No global tensor rank, complete decoder, physical speedup or competition superiority claim.',
   sources=sources,r3_baseline_sha256=BASELINE_SHA,r3_study_sha256=f['r3_study_sha256'],r3_evidence_id=f['r3_evidence_id'],rank_lower_bounds=bounds,structural_family=family,
   binary_walk=binary,outer_walk=outer_walk,actual_binary_walk_attempts=sum(z['stats']['attempted']for z in binary),actual_outer_walk_attempts=sum(z['stats']['attempted']for z in outer_walk),actual_native_compiler_trials=sum(z['actual_compiler_trials']for z in compiled),rows=rows,elapsed_ms=round((time.monotonic()-begin)*1000))

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--repo-root',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--binary-trials',type=int,default=3000000);p.add_argument('--outer-trials',type=int,default=2500000);p.add_argument('--native-trials',type=int,default=40000);a=p.parse_args()
 repos={k:str((a.repo_root/k).resolve())for k in r2.PINS};r=run_study(repos,binary_trials=a.binary_trials,outer_trials=a.outer_trials,native_trials=a.native_trials)
 a.output.write_text(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n')
 print([(x['label'],x['r3_resources'],x['r4_resources'],x['selected_policy'],x['mismatches'],x['all_gate_omissions_rejected'])for x in r['rows']]);print({k:v for k,v in r.items()if k.startswith('actual_')or k in ('passed','elapsed_ms')});assert r['passed']
