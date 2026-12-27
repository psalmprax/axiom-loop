from pathlib import Path
import sys,os,time,json,hashlib,subprocess,resource
from oracle import truth
P=Path(__file__).parent;S=P.parent/'axiom-ir-loop-r1';F=P/'synthesis-fixtures.json'
def independent(n,g):
 # Independent bit-list oracle, no proposal imports/bit-mask helpers.
 count={k:0 for k in ('CCX','CX','X','SWAP')};ready=[0]*n
 out=[]
 for x in range(1<<n):
  bits=[(x>>j)&1 for j in range(n)]
  for op,*q in g:
   if op=='CNOT':op='CX'
   ar={'X':1,'CX':2,'CCX':3,'SWAP':2}
   assert op in ar and len(q)==ar[op] and len(set(q))==len(q) and all(0<=j<n for j in q)
   if op=='X':bits[q[0]]=1-bits[q[0]]
   elif op=='CX':bits[q[1]]=(bits[q[1]]+bits[q[0]])%2
   elif op=='CCX':bits[q[2]]=(bits[q[2]]+bits[q[0]]*bits[q[1]])%2
   elif op=='SWAP':bits[q[0]],bits[q[1]]=bits[q[1]],bits[q[0]]
   else:raise ValueError(op)
  out.append(sum(v*(2**j) for j,v in enumerate(bits)))
 for op,*q in g:
  if op=='CNOT':op='CX'
  count[op]+=1;level=1+max(ready[j] for j in q)
  for j in q:ready[j]=level
 return out,{'gate_count':sum(count.values()),'native':count,'depth':max(ready,default=0),'weighted_cost':7*count['CCX']+3*count['SWAP']+count['CX']+count['X']}
def child(id):
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(int(1.5*2**30),int(1.5*2**30)))
 sys.path.insert(0,str(P.parent/'ap-ir-r1'));sys.path.insert(0,str(S));from axiom_loop.quantum.reversible_designer import synthesize
 f=next(x for x in json.loads(F.read_text())['reversible'] if x['id']==id);n=f['n'];st=time.perf_counter();r=synthesize(n,f['source']);elapsed=time.perf_counter()-st
 s,sm=independent(n,r['selected']);b,bm=independent(n,r['baseline']);o,om=independent(n,f['source'])
 assert s==b==o==f['expected_permutation'];assert len(set(s))==1<<n;assert sorted(s)==list(range(1<<n))
 assert sm['weighted_cost']==r['selected_metrics']['weighted_cost'] and bm['weighted_cost']==r['baseline_metrics']['weighted_cost'] and om['weighted_cost']==r['source_metrics']['weighted_cost']
 assert sm['weighted_cost']<=bm['weighted_cost']
 return {'id':id,'n':n,'family':f['family'],'status':'pass','selection_status':r['status'],'selected_kind':r['selected_kind'],'baseline_kind':r['baseline_kind'],'degree':r['degree'],'control_rank':r['control_rank'],'wall_s':elapsed,'checked_basis_states':len(s),'permutation_sha256':hashlib.sha256(bytes(s)).hexdigest(),'source_gates':f['source'],'selected_gates':r['selected'],'baseline_gates':r['baseline'],'selected_metrics':sm,'baseline_metrics':bm,'source_metrics':om,'rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
def run():
 rows=[]
 for f in json.loads(F.read_text())['reversible']:
  try:
   p=subprocess.run([sys.executable,__file__,'--child',f['id']],capture_output=True,text=True,timeout=25)
   r=json.loads(p.stdout.splitlines()[-1]) if p.returncode==0 else {'id':f['id'],'n':f['n'],'status':'failed','stderr':p.stderr[-3000:]}
  except subprocess.TimeoutExpired:r={'id':f['id'],'n':f['n'],'status':'timeout','timeout_s':25}
  rows.append(r);print(f['id'],r['status'],r.get('selected_kind'),r.get('wall_s'),flush=True)
  (P/'reversible-results.json').write_text(json.dumps({'fixture_sha256':hashlib.sha256(F.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256((S/'axiom_loop/quantum/reversible_designer.py').read_bytes()).hexdigest(),'rows':rows},indent=2))
if __name__=='__main__':
 if '--child'in sys.argv:print(json.dumps(child(sys.argv[2])))
 else:run()
