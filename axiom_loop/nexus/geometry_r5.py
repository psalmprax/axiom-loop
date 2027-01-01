"""R5 exact quotient obstruction and shortest-path native parity windows.
No stochastic rank walk is repeated. The rank lower bound is restricted to
the existing GF4 outer pair span plus one independent exterior direction.
"""
from __future__ import annotations
import copy,hashlib,json,random,re,subprocess,tempfile,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
try:
 from . import geometry_r4 as r4
 from . import geometry_r3 as r3
 from . import geometry_upgrade as r2
except ImportError:
 import geometry_r4 as r4
 import geometry_r3 as r3
 import geometry_upgrade as r2
P=Path(__file__).resolve().parent
BASELINE_SHA='05c6c3a2863a11d1545d05341c080bd8e223640df2d777e9b14398c8d3cf9a1b'
def frozen():
 raw=(P/'geometry-r4-baseline.json').read_bytes()
 if hashlib.sha256(raw).hexdigest()!=BASELINE_SHA:raise ValueError('R4 geometry baseline digest')
 return json.loads(raw)
def sc(a,c):
 if not c:return 0
 if c==1:return a
 mask=int('55'*max(1,(a.bit_length()+7)//8),16);lo=a&mask;hi=(a>>1)&mask
 v=hi|((lo^hi)<<1);return v if c==2 else v^a
def norm(t):
 a=list(t)
 for k in range(3):
  assert a[k]
  p=(a[k]&-a[k]).bit_length()-1;p//=2;c=(a[k]>>(2*p))&3
  a[k]=sc(a[k],1 if c==1 else c^1);a[3]=sc(a[3],c)
 return a
def matrix(a,b):return sum(sc(b,(a>>(2*i))&3)<<(12*i)for i in range(6))
def gf4_basis(vs):
 B={}
 for i,v in enumerate(vs):
  tag=1<<(2*i)
  for p,(x,t)in sorted(B.items(),reverse=True):
   c=(v>>(2*p))&3
   if c:v^=sc(x,c);tag^=sc(t,c)
  if v:
   p=(v.bit_length()-1)//2;c=(v>>(2*p))&3;D=1 if c==1 else c^1;B[p]=(sc(v,D),sc(tag,D))
 return B
def gf4_reduce(B,v):
 tag=0
 for p,(x,t)in sorted(B.items(),reverse=True):
  c=(v>>(2*p))&3
  if c:v^=sc(x,c);tag^=sc(t,c)
 return v,tag
def int_stats(s,first):
 line=next(l for l in s.splitlines()if l.startswith(first+' '))
 tok=line.split();return {tok[i]:int(tok[i+1])for i in range(0,len(tok)-1,2)if tok[i]!='seconds'}
def command(args):
 t=time.monotonic();z=subprocess.run([str(x)for x in args],check=True,capture_output=True,text=True);return z.stdout,round((time.monotonic()-t)*1000)
def write_table(p,rows):
 p.write_text('\n'.join(' '.join(map(str,x))for x in rows)+'\n')
def read_table(p):return [list(map(int,l.split()))for l in p.read_text().splitlines()if l.strip()]
def independent_quotient_controls(terms,receipt,seed=202612312810):
 # Independent Python reduction, all internal points and a representative
 # fixed sample of the actual shared-class points. Every listed point's
 # matrix identity is additionally checked in the complete C++ solver.
 B=gf4_basis([matrix(a,b)for a,b,c,w in terms]);assert len(B)==14
 lines=receipt.read_text().splitlines();n=int(lines[0].split()[1]);assert n==20;checks=0
 for l in lines[1:n+1]:
  a,b,t,c=map(int,l.split());r,z=gf4_reduce(B,sc(matrix(a,b),c));assert r==0 and z==t;checks+=1
 entries=[];i=n+1;classes=0
 while i<len(lines):
  _,count,hi,lo=lines[i].split();count=int(count);q=(int(hi)<<64)|int(lo);classes+=1
  for l in lines[i+1:i+1+count]:entries.append((q,list(map(int,l.split()))))
  i+=1+count
 assert classes==14078 and len(entries)==56340
 rng=random.Random(seed)
 for j in rng.sample(range(len(entries)),2048):
  q,(a,b,t,c)=entries[j];r,z=gf4_reduce(B,sc(matrix(a,b),c));assert r==q and z==t;checks+=1
 return dict(independent_python_rank=len(B),actual_internal_checks=n,actual_shared_sample_checks=2048,independent_python_checks=checks,shared_point_count=len(entries))

def split_banks(g):
 seq=[[],[],[]];j=0
 for op,*q in g:
  if op=='CX':
   a,b=q;k=a//12;assert k==b//12
   if k==2:a,b=b,a
   seq[k].append([0,a%12,b%12])
  else:
   assert op=='CCX' and all(q[k]//12==k for k in range(3))
   for k in range(3):seq[k].append([1,j,q[k]%12])
   j+=1
 assert j==42;return seq
def bank_signature(seq):
 rows=[1<<i for i in range(12)];marks=[]
 for op,a,b in seq:
  if op==0:assert 0<=a<12 and 0<=b<12 and a!=b;rows[b]^=rows[a]
  else:assert op==1 and 0<=b<12;marks.append([a,rows[b]])
 return marks,rows
def join_banks(banks):
 pos=[0]*3;g=[]
 def emit(k,e):
  a,b=e[1:];assert e[0]==0
  if k==2:a,b=b,a
  g.append(['CX',k*12+a,k*12+b])
 for t in range(42):
  piv=[]
  for k in range(3):
   while banks[k][pos[k]][0]==0:emit(k,banks[k][pos[k]]);pos[k]+=1
   e=banks[k][pos[k]];assert e[0]==1 and e[1]==t;piv.append(k*12+e[2]);pos[k]+=1
  g.append(['CCX',*piv])
 for k in range(3):
  while pos[k]<len(banks[k]):emit(k,banks[k][pos[k]]);pos[k]+=1
 return g
def encode_gates(g):return [[1,*q]if op=='CCX'else [0,*q,-1]for op,*q in g]
def decode_gates(s):return [['CCX',a,b,c]if op else ['CX',a,b]for op,a,b,c in s]
def run_study(repos):
 begin=time.monotonic();sources=r2.init(repos);base=frozen();rows=base['rows']
 from axiom_gtc import axiom_ir_ff as gtc
 from apedp_dyn import axiom_ir_certificate as ap
 from scientia_x import omega_ir_field_search as search
 # Fresh holdouts frozen before any native candidate decisions.
 panels=[]
 for i in range(2):
  rng=random.Random(3107342026+i);s={(rng.randrange(4096),rng.randrange(4096),rng.randrange(4096))for _ in range(2048)}
  assert len(s)==2048;s=sorted(s)+[(1<<i,1<<j,rng.randrange(4096))for i in range(12)for j in range(12)];assert len(s)==len(set(s));panels.append(s)
 output=Path(repos['study_output']);output.mkdir(parents=True,exist_ok=True)
 outer,outer_verify,expand=r4.gf4_seed(search);outer=list(map(norm,outer));outer_verify(outer)
 assert len(outer)==14
 with tempfile.TemporaryDirectory(prefix='nexus-geometry-r5-')as td:
  w=Path(td)
  names=[('quotient','outer_quotient_r5.cpp'),('extension','outer_extension_r5.cpp'),('window','window_resynth_r5.cpp'),('depth','depth_walk_r5.cpp')]
  for name,path in names:command(['g++','-O3','-std=c++17',P/path,'-o',w/name])
  write_table(output/'outer-seed.txt',outer)
  qlog,qms=command([w/'quotient',output/'outer-seed.txt',output/'outer-buckets.txt']);(output/'outer-buckets.log').write_text(qlog)
  elog,ems=command([w/'extension',output/'outer-seed.txt',output/'outer-buckets.txt',output/'outer-rank13-candidate.txt']);(output/'outer-extension.log').write_text(elog)
  qstats=int_stats(qlog,'rank');estats=int_stats(elog,'processed')
  assert qstats['pair_count']==1863225 and qstats['inside']==20 and qstats['residual_classes']==1820943
  assert estats['processed']==qstats['shared_classes']==14078 and estats['found']==0 and estats['full_projection_passes']==0
  assert output.joinpath('outer-rank13-candidate.txt').stat().st_size==0
  hist={int(a):int(b)for a,b in re.findall(r'size (\d+) classes (\d+)',qlog)}
  assert sum(hist.values())==qstats['residual_classes'] and sum(k*v for k,v in hist.items())==qstats['external']
  control=independent_quotient_controls(outer,output/'outer-buckets.txt')
  # Frozen R4 proof and current local row-frame marker contract.
  native=[]
  for row in rows:
   i=row['label'];old=row['payload'];ts=old['terms'];r4.exact_admit(old,ts,old['gates'],gtc,ap);assert r2.resources(old['gates'])==row['resources']
   banks=split_banks(old['gates']);sig=[bank_signature(b)for b in banks]
   for k in range(3):write_table(output/f'win-{i}-{k}.txt',banks[k])
   for kind,rounds,maxcx,maxevents in [('wide',4,8,20),('deep',5,10,24)]:
    def one(k):
     path=output/f'win-{kind}-{i}-{k}.txt';lg,ms=command([w/'window',output/f'win-{i}-{k}.txt',path,rounds,maxcx,maxevents]);(output/f'win-{kind}-{i}-{k}.log').write_text(lg)
     b=read_table(path);assert bank_signature(b)==sig[k];return b,dict(bank=k,ms=ms,stats=int_stats(lg,'initial'),log=lg.splitlines(),bank_signature_exact=True)
    with ThreadPoolExecutor(max_workers=3)as pool:res=list(pool.map(one,range(3)))
    g=join_banks([a[0]for a in res]);assert r2.symbolic(g)==r2.expected_anf(old['source_tensor']);g,sch=r3.commute_schedule(g,202612312444+i,192)
    native.append(dict(label=i,kind=kind,gates=g,resources=r2.resources(g),window_receipts=[a[1]for a in res],schedule=sch))
   native.append(dict(label=i,kind='base',gates=old['gates'],resources=row['resources'],window_receipts=[]))
  def depth_case(z):
   i=z['label'];kind=z['kind'];path=output/f'depth-{kind}-{i}.txt';out=output/f'depth-out-{kind}-{i}.txt';write_table(path,encode_gates(z['gates']))
   lg,ms=command([w/'depth',path,out,250000,202612312555+i*10]);(output/f'depth-{kind}-{i}.log').write_text(lg)
   g=decode_gates(read_table(out));old=rows[i]['payload'];assert r2.symbolic(g)==r2.expected_anf(old['source_tensor']);assert sorted(g)==sorted(z['gates'])
   p,proof=r4.exact_admit(old,old['terms'],g,gtc,ap);return {**z,'gates':g,'resources':r2.resources(g),'depth_receipt':dict(ms=ms,stats=int_stats(lg,'initial_depth'),log=lg.splitlines())}
  with ThreadPoolExecutor(max_workers=3)as pool:final=list(pool.map(depth_case,native))
 result=[]
 for row in rows:
  i=row['label'];old=row['payload'];res=row['resources'];pool=[z for z in final if z['label']==i]
  admitted=[z for z in pool if all(z['resources'][k]<=res[k]for k in ('cx','ccx','width','scratch','wire_dependency_depth'))]
  best=min(admitted,key=lambda z:(z['resources']['cx'],z['resources']['wire_dependency_depth'],z['kind']))
  g=best['gates'];p,proof=r4.exact_admit(old,old['terms'],g,gtc,ap);target=r2.expected_anf(old['source_tensor'])
  errors=sum(r2.literal(g,a|(b<<12)|(t<<24))!=((a|(b<<12)|(t<<24))^(r2.mul(r2.lin(old['field']['left_to_poly'],a),b)<<24))for a,b,t in panels[i])
  omitted=sum(r2.symbolic(g[:j]+g[j+1:])!=target for j in range(len(g)))
  wrong=[([q[0],q[2],q[1]]if q[0]=='CX'and q[1]>=24 and q[2]>=24 else q)for q in g]
  phase=copy.deepcopy(p);phase['gates'].append(['CZ',0,1]);phase['resources']=gtc.gate_resources(phase['gates'],36)
  badphase=r2.refuse(lambda:ap.verify_ff(phase));wrongdual=r2.symbolic(wrong)!=target
  good=errors==0 and omitted==len(g)and badphase and wrongdual
  result.append(dict(label=i,r4_resources=res,r5_resources=best['resources'],selected_policy=best['kind'],strict_improvement=best['resources']!=res,passed=good,
   fresh_holdout_pairs=len(panels[i]),holdout_commitment=r2.digest(panels[i]),mismatches=errors,all_gate_omissions_rejected=omitted,omission_total=len(g),wrong_dual_refused=wrongdual,phase_tamper_refused=badphase,
   exact_anf_assignments_analytically_certified=2**36,best_payload=r2.jsonable(p),independent_ff_receipt=r2.jsonable(proof),
   portfolio=[{k:v for k,v in z.items()if k!='gates'}|{'admissible':z in admitted}for z in pool]))
 out=dict(passed=all(r['passed']for r in result),scope='Exact GF4 outer single-direction span-extension rank obstruction and bounded local shortest-path/commuting parity-frame resynthesis on actual R4 quantum kernels; no global rank optimum, CCX reduction, complete decoder or physical superiority claim.',
  sources=sources,r4_baseline_sha256=BASELINE_SHA,r4_evidence_id=base['r4_evidence_id'],r4_study_sha256=base['r4_study_sha256'],
  outer_rank=dict(outer_terms=len(outer),independently_verified_outer_basis_pairs=36,quotient=qstats,residual_histogram={str(k):v for k,v in hist.items()},extension=estats,independent_controls=control,
  scoped_minimum_rank=14,scope='No rank<=13 in W or any W plus one external projective quotient direction; at least two independent exterior directions needed for rank reduction. Singleton classes cannot cancel nonzero residual.',quotient_ms=qms,extension_ms=ems),
  actual_rank_one_matrices=qstats['pair_count'],actual_internal_projection_checks=estats['internal_projection_checks'],actual_native_window_queries=sum(b['stats']['exact_windows']for z in final for b in z['window_receipts']),actual_native_window_nodes=sum(b['stats']['visited_nodes']for z in final for b in z['window_receipts']),
  native_window_truncations=sum(b['stats']['truncated']for z in final for b in z['window_receipts']),actual_depth_search_trials=sum(z['depth_receipt']['stats']['trials']for z in final),rows=result,elapsed_ms=round((time.monotonic()-begin)*1000))
 (output/'geometry-r5-result.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n')
 return out
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--repo-root',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
 repos={k:str((a.repo_root/k).resolve())for k in r2.PINS};repos['study_output']=str(a.output.resolve());r=run_study(repos)
 print([(x['label'],x['r4_resources'],x['r5_resources'],x['selected_policy'],x['mismatches'],x['all_gate_omissions_rejected'])for x in r['rows']]);print({k:v for k,v in r.items()if k.startswith('actual_')or k in ('passed','elapsed_ms','native_window_truncations')});assert r['passed']
