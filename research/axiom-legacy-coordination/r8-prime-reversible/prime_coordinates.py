"""Cost-bearing prime-derived invariant-coordinate search, fixed-budget controls.

All proposals stay inside independently derived GF(2) control/radical subspaces.
Prime residues only choose elementary invertible shears; primes are not a
new algebraic field for these Boolean maps. Physical affine gates counted.
"""
import argparse,json,random,time,hashlib,heapq
from pathlib import Path
from collections import Counter
from axiom_loop.quantum import symbolic_reversible_designer as r6,symbolic_reversible_designer_r61 as r61,reversible_designer as local
from apedp_dyn.vqc_batch_verifier import verify_symbolic_reversible_synthesis,verify_reversible_synthesis
SEED=80183973
POLICIES=('identity','prime','gray','shuffled-prime','random-gl')

def primes(n=4000):
 out=[];k=2
 while len(out)<n:
  if all(k%p for p in out if p*p<=k):out.append(k)
  k+=1
 return out
P=primes()

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def cases(repo):
 specs=[('docs/evidence/axiom-symbolic-reversible-designer-r6.json',['connected-quadratic-16-1','connected-quadratic-32-1','connected-quadratic-64-1','connected-quadratic-128-1']),('docs/evidence/axiom-symbolic-fanout-r61.json',['vector-family-32-1','vector-family-128-1']),('docs/evidence/symbolic-r6-independent/symbolic-reversible-results.json',['connected_quadratic_32_823207_0','connected_quadratic_128_8212807_0'])]
 for file,names in specs:
  p=repo/file;rows=json.loads(p.read_text())['rows'];by={x.get('name',x.get('id')):x for x in rows}
  for name in names:
   x=by[name];n=x['n'];g=x.get('source',x.get('source_gates'));inc=x.get('selected',x.get('selected_gates'));yield {'name':name,'n':n,'source':r6.canonical(n,g),'incumbent':r6.canonical(n,inc),'witness':x.get('coordinate_witness'),'origin':file,'origin_sha256':sha(p)}

def base_basis(case,a,rows):
 n=case['n'];w=case['witness']
 if w:
  C=list(w['input_basis_columns']);piv=list(w['control_positions']);free=list(w['target_positions']);return piv,free,C,'archived-informed-coordinate'
 piv,free,K=r6.radical(rows,n,list(range(n)));C=[1<<i for i in range(n)]
 for j,k in zip(free,K):C[j]=k
 return piv,free,C,'canonical-RREF-coordinate'

def stream(policy,case_id,candidate,steps):
 off=(case_id*97+candidate*37)% (len(P)-2*steps-1);vals=P[off:off+2*steps];rng=random.Random(SEED+case_id*1009+candidate*313)
 if policy=='prime':return vals
 if policy=='shuffled-prime':rng.shuffle(vals);return vals
 if policy=='gray':return [(i^(i>>1)) for i in range(off,off+2*steps)]
 if policy=='random-gl':return [rng.randrange(1<<32) for _ in range(2*steps)]
 raise ValueError(policy)

def perturb(C,piv,free,policy,case_id,candidate):
 steps=2+2*candidate;vals=stream(policy,case_id,candidate,steps);cols=C[:];ops=[]
 for k in range(steps):
  group=piv if k%2==0 else free
  if len(group)<2:group=free if group==piv else piv
  if len(group)<2:continue
  m=len(group);u=vals[2*k]%m;v=vals[2*k+1]%(m-1);v+=v>=u;a,b=group[u],group[v];cols[a]^=cols[b];ops.append([a,b])
 return cols,ops

def realization(a,n,piv,free,C,pol):
 direct,w=r6.candidate(a,n,piv,free,C);k=w['linear_prefix_gates'];l=w['linear_suffix_gates'];pre=direct[:k];suf=direct[-l:] if l else []
 fan,st=r61.grouped_updates(n,w,pre,heavy_first=True);g=min((direct,pre+fan+suf),key=lambda c:local.score(n,c))
 if r6.propagate(n,g)[0]!=pol:raise ArithmeticError('candidate ANF mismatch')
 return g,{'prefix_gates':k,'suffix_gates':l,'fanout_stats':st,'direct_metrics':local.metrics(n,direct),'chosen_metrics':local.metrics(n,g)}

def experiment(repo,budget=4):
 results=[]
 for case_id,c in enumerate(cases(repo)):
  n=c['n'];g=c['source'];pol,_=r6.propagate(n,g);a=r6.vector_coefficients(pol);rows=r6.polar_rows(a,n);piv,free,C,base_kind=base_basis(c,a,rows);assert len(piv)+len(free)==n
  inc=c['incumbent'];incm=local.metrics(n,inc);assert r6.propagate(n,inc)[0]==pol
  base,bs=realization(a,n,piv,free,C,pol);bm=local.metrics(n,base);policy_results={}
  for policy in POLICIES:
   best=base;best_cols=C;attempts=[{'index':0,'status':'EXACT','metrics':bm,'shears':[],'basis_sha256':hashlib.sha256(json.dumps(C).encode()).hexdigest()}];t=time.perf_counter()
   if policy!='identity':
    for i in range(1,budget):
     cols,ops=perturb(C,piv,free,policy,case_id,i)
     try:
      candidate,info=realization(a,n,piv,free,cols,pol);m=local.metrics(n,candidate);attempts.append({'index':i,'status':'EXACT','metrics':m,'shears':ops,'basis_sha256':hashlib.sha256(json.dumps(cols).encode()).hexdigest(),'synthesis':info})
      if local.score(n,candidate)<local.score(n,best):best,best_cols=candidate,cols
     except (ValueError,r6.SymbolicLimit) as e:attempts.append({'index':i,'status':'REJECTED','shears':ops,'reason':str(e)})
   cert=verify_symbolic_reversible_synthesis(n,g,best);metrics=local.metrics(n,best);policy_results[policy]={'best_metrics':metrics,'best_gates':best,'best_basis_columns':best_cols,'attempts':attempts,'elapsed_s':time.perf_counter()-t,'certificate':cert,'beats_archived_incumbent':local.score(n,best)<local.score(n,inc)}
  out={'name':c['name'],'n':n,'origin':c['origin'],'origin_sha256':c['origin_sha256'],'source':g,'incumbent':inc,'incumbent_metrics':incm,'base_kind':base_kind,'control_rank':len(piv),'radical_dimension':len(free),'identity_metrics':bm,'policies':policy_results};results.append(out)
  print(c['name'],n,'inc',incm['weighted_cost'],{k:v['best_metrics']['weighted_cost'] for k,v in policy_results.items()},flush=True)
 return {'schema':'axiom.prime-coordinate-search/v1','seed':SEED,'candidate_budget_per_policy':budget,'scope':'same base coordinate and exact candidate synthesis; each nonidentity policy gets same 3 proposal counts and same shear count per proposal; identity only one distinct baseline; all affine gates and nonlinear fanout counted; no prime-specific theorem','rows':results}

# Three-wire complete weighted gate-graph control; exact optimum provides
# a strong negative for claims that a costly relabel beats exact synthesis.
def gate_perms():
 n=3;G=[('X',i) for i in range(n)]+[('CX',i,j) for i in range(n) for j in range(n) if i!=j]+[('CCX',*(i for i in range(n) if i!=j),j) for j in range(n)]+[('SWAP',i,j) for i in range(n) for j in range(i+1,n)]
 return [(g,local.evaluate(n,[g]),local.metrics(n,[g])['weighted_cost']) for g in G]
def compose(a,b):return tuple(a[x] for x in b)
def inverse(p):return tuple(p.index(i) for i in range(len(p)))
def shortest():
 ident=tuple(range(8));d={ident:0};parent={};heap=[(0,ident)];G=gate_perms()
 while heap:
  c,u=heapq.heappop(heap)
  if c!=d[u]:continue
  for g,p,w in G:
   v=compose(p,u);nc=c+w
   if nc<d.get(v,10**9):d[v]=nc;parent[v]=(u,g);heapq.heappush(heap,(nc,v))
 return d,parent

def nonlinear_control():
 d,parent=shortest();rng=random.Random(SEED+17);assert len(d)==40320
 def circuit(p):
  g=[]
  while p in parent:p,a=parent[p];g.append(a)
  return g[::-1]
 def rank_residue(p,q):
  residues=[p*x%q for x in range(8)];s=sorted(residues);return tuple(s.index(x) for x in residues)
 policies={'prime-residue':[rank_residue(p,q) for p,q in ((2,11),(3,13),(5,17),(7,19))],'gray':[tuple((x^(x>>1))^i for x in range(8)) for i in range(4)],'shuffled':[tuple(rng.sample(range(8),8)) for _ in range(4)]}
 G=gate_perms();sources=[local.evaluate(3,[('X',0)]),local.evaluate(3,[('CX',0,1)]),local.evaluate(3,[('CCX',0,1,2)])]+[local.evaluate(3,[rng.choice(G)[0] for _ in range(10)]) for _ in range(9)];rows=[]
 for f in sources:
  out={'truth':f,'optimal_weighted_cost':d[f],'policies':{}}
  for name,ps in policies.items():
   opts=[]
   for p in ps:
    pi=inverse(p);inside=compose(p,compose(f,pi));cost=d[p]+d[inside]+d[pi];g=circuit(p)+circuit(inside)+circuit(pi);verify_reversible_synthesis(3,circuit(f),g);assert cost>=d[f];opts.append({'coordinate':p,'transform_cost':d[p]+d[pi],'inside_cost':d[inside],'total_cost':cost})
   out['policies'][name]=opts
  rows.append(out)
 return {'states':len(d),'scope':'complete 3-wire weighted Dijkstra over X/CX/CCX/SWAP; prime-residue rank permutations and controls include both transform costs; no permutation can beat exact unconstrained optimum','rows':rows}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repository',type=Path);p.add_argument('output',type=Path);p.add_argument('--budget',type=int,default=4);p.add_argument('--nonlinear',action='store_true');x=p.parse_args();d=nonlinear_control() if x.nonlinear else experiment(x.repository,x.budget);x.output.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
