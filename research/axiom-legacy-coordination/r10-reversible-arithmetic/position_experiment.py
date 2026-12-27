"""Frozen position-selection test on actual cost-bearing reversible charts.

Arithmetic orderings see candidate positions only, never candidate scores.
Independent random GL perturbation pool frozen before evaluating any cost.
Exact circuit realization and APEDP ANF proof on every completed candidate.
"""
import argparse,json,random,hashlib,time,statistics,math
from decimal import Decimal,localcontext
from pathlib import Path
from axiom_loop.quantum import symbolic_reversible_designer as r6,symbolic_reversible_designer_r61 as r61,reversible_designer as local
from apedp_dyn.vqc_batch_verifier import verify_symbolic_reversible_synthesis
SEED=100073619
NULL_SEED=100073621
N=24
BUDGETS=(4,8)
REPS=2000

def sh(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def prime(i):return i>=2 and all(i%j for j in range(2,math.isqrt(i)+1))
def fibonacci(n):
 a,b=1,2;out=set()
 while a<=n:out.add(a);a,b=b,a+b
 return out

def orders(n=N):
 pos=list(range(1,n+1));fib=fibonacci(n);rng=random.Random(100073627);random_order=pos[:];rng.shuffle(random_order)
 out={'natural':pos,'odd_first':sorted(pos,key=lambda i:(i%2==0,i)),'even_first':sorted(pos,key=lambda i:(i%2==1,i)),
 'prime_first':sorted(pos,key=lambda i:(not prime(i),i)),'nonprime_first':sorted(pos,key=lambda i:(prime(i),i)),
 'power2_first':sorted(pos,key=lambda i:(bool(i&(i-1)),i)),'exponent_mod29':sorted(pos,key=lambda i:(pow(2,i-1,29),i)),
 'square_first':sorted(pos,key=lambda i:(math.isqrt(i)**2!=i,i)),'fibonacci_first':sorted(pos,key=lambda i:(i not in fib,i)),
 'gray_order':sorted(pos,key=lambda i:((i-1)^((i-1)>>1),i)),'random_fixed':random_order}
 gaps={}
 with localcontext() as c:
  c.prec=80
  constants={'pi':Decimal('3.14159265358979323846264338327950288419716939937510582097494459230781640628620899'),'e':Decimal(1).exp(),'phi':(Decimal(5).sqrt()+1)/2,'sqrt2':Decimal(2).sqrt()}
  for name,k in constants.items():
   v=[(Decimal(i)*k) % 1 for i in pos];s=sorted(v);gaps[name]=str(min(b-a for a,b in zip(s,s[1:])));out[name+'_rotation']=sorted(pos,key=lambda i:(v[i-1],i))
 assert all(sorted(v)==pos for v in out.values())
 return out,gaps

def sources(repo):
 specs=[('docs/evidence/axiom-symbolic-fanout-r61.json',[f'vector-family-{n}-0' for n in (16,32,64,128)]),('docs/evidence/symbolic-r6-independent/symbolic-reversible-results.json',['connected_quadratic_24_822407_0','connected_quadratic_24_822407_1','connected_quadratic_64_826407_0','connected_quadratic_64_826407_1']),('docs/evidence/fanout-r61-independent/fanout-r61-final-results.json',['fanout_16_671601_0','fanout_32_673201_0','fanout_64_676401_0','fanout_128_6712801_0'])]
 for file,names in specs:
  p=repo/file;rows=json.loads(p.read_text())['rows'];by={x.get('name',x.get('id')):x for x in rows}
  for name in names:
   x=by[name];n=x['n'];yield name,n,r6.canonical(n,x.get('source',x.get('source_gates'))),r6.canonical(n,x.get('selected',x.get('selected_gates'))),x.get('coordinate_witness'),file,sh(p)

def freeze(repo,out):
 rng=random.Random(SEED);rows=[];order,gaps=orders()
 for name,n,g,inc,w,file,sha in sources(repo):
  pol,_=r6.propagate(n,g);a=r6.vector_coefficients(pol);rows0=r6.polar_rows(a,n)
  if w:piv=list(w['control_positions']);free=list(w['target_positions']);C=list(w['input_basis_columns']);base='archived coordinate'
  else:
   piv,free,K=r6.radical(rows0,n,list(range(n)));C=[1<<i for i in range(n)]
   for j,k in zip(free,K):C[j]=k
   base='canonical RREF'
  candidates=[]
  for i in range(1,N+1):
   ops=[]
   for j in range(6):
    group=piv if j%2==0 else free
    if len(group)<2:group=free if group==piv else piv
    if len(group)>=2:u,v=rng.sample(group,2);ops.append([u,v])
   candidates.append({'position':i,'shears':ops})
  rows.append({'name':name,'n':n,'source':g,'incumbent':inc,'source_receipt':file,'receipt_sha256':sha,'base_kind':base,'control_positions':piv,'target_positions':free,'base_columns':C,'candidates':candidates})
 d={'schema':'axiom.r10-position-fixture/v1','seed':SEED,'null_seed':NULL_SEED,'candidate_count':N,'budgets':BUDGETS,'permutation_repetitions':REPS,'orderings':order,'rotation_min_adjacent_gap':gaps,'primary':'sum relative retained weighted saving at budgets4 and8; CCX nonincrease required; Holm all ordering×budget tests','secondary':'Spearman rank correlation of full ordering with exact weighted cost, Holm together with primary; positive means early positions cheaper','rows':rows};out.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n');print('fixture frozen',sh(out),len(rows),'maps',flush=True)

def realization(a,n,piv,free,C,pol):
 direct,w=r6.candidate(a,n,piv,free,C);k=w['linear_prefix_gates'];l=w['linear_suffix_gates'];pre=direct[:k];suf=direct[-l:] if l else []
 fan,st=r61.grouped_updates(n,w,pre,heavy_first=True);g=min((direct,pre+fan+suf),key=lambda c:local.score(n,c))
 if r6.propagate(n,g)[0]!=pol:raise ArithmeticError('candidate ANF mismatch')
 return g

def evaluate(fixture,out):
 d=json.loads(fixture.read_text());rows=[]
 for x in d['rows']:
  g=x['source'];n=x['n'];pol,_=r6.propagate(n,r6.canonical(n,g));a=r6.vector_coefficients(pol);inc=x['incumbent'];incm=local.metrics(n,inc);assert r6.propagate(n,r6.canonical(n,inc))[0]==pol;results=[]
  for trial in x['candidates']:
   C=x['base_columns'][:]
   for u,v in trial['shears']:C[u]^=C[v]
   try:
    c=realization(a,n,x['control_positions'],x['target_positions'],C,pol);m=local.metrics(n,c);cert=verify_symbolic_reversible_synthesis(n,g,c);results.append({'position':trial['position'],'status':'EXACT','metrics':m,'admitted':m['weighted_cost']<incm['weighted_cost'] and m['ccx']<=incm['ccx'],'certificate':cert,'gates':c})
   except (ValueError,r6.SymbolicLimit) as e:results.append({'position':trial['position'],'status':'REJECTED','reason':str(e),'admitted':False})
  row={'name':x['name'],'n':n,'incumbent_metrics':incm,'candidates':results};rows.append(row);print(x['name'],'exact',sum(r['status']=='EXACT' for r in results),'admitted',sum(r['admitted'] for r in results),flush=True)
  out.write_text(json.dumps({'schema':'axiom.r10-position-evaluation/v1','fixture_sha256':sh(fixture),'rows':rows},indent=2,sort_keys=True)+'\n')

def tied_ranks(vals):
 order=sorted(range(len(vals)),key=vals.__getitem__);r=[0.0]*len(vals);i=0
 while i<len(order):
  j=i+1
  while j<len(order) and vals[order[j]]==vals[order[i]]:j+=1
  rank=(i+j-1)/2+1
  for k in order[i:j]:r[k]=rank
  i=j
 return r

def stat_rows(d,ev):
 by={x['name']:x for x in ev['rows']};out=[]
 for x in d['rows']:
  r=by[x['name']];inc=r['incumbent_metrics']['weighted_cost'];valid=[z['metrics']['weighted_cost'] for z in r['candidates'] if z['status']=='EXACT'];worst=max(valid+[inc])+1;costs=[z['metrics']['weighted_cost'] if z['status']=='EXACT' else worst for z in r['candidates']];gain=[(inc-z['metrics']['weighted_cost'])/inc if z['admitted'] and inc else 0 for z in r['candidates']];rr=tied_ranks(costs);center=(len(rr)+1)/2;dev=[v-center for v in rr];den=math.sqrt(sum(v*v for v in dev)*sum((i-center)**2 for i in range(1,len(rr)+1)));out.append((gain,dev,den))
 return out

def analyze(fixture,evaluation,out):
 d=json.loads(fixture.read_text());ev=json.loads(evaluation.read_text());assert ev['fixture_sha256']==sh(fixture) and len(ev['rows'])==len(d['rows']);data=stat_rows(d,ev);rng=random.Random(d['null_seed']);orders0={k:[i-1 for i in v] for k,v in d['orderings'].items()};keys=[(m,b) for m in orders0 for b in d['budgets']]+[(m,'spearman') for m in orders0];center=(N+1)/2
 def allstats(dat):
  ans={}
  for name,order in orders0.items():
   for b in d['budgets']:ans[name,b]=sum(max(g[i] for i in order[:b]) for g,_,_ in dat)
   ans[name,'spearman']=sum(sum((j+1-center)*dev[i] for j,i in enumerate(order))/den if den else 0.0 for _,dev,den in dat)/len(dat)
  return ans
 obs=allstats(data);null={k:[] for k in keys};ge={k:0 for k in keys}
 for _ in range(d['permutation_repetitions']):
  dat=[]
  for g,r,den in data:
   p=list(range(N));rng.shuffle(p);dat.append(([g[i] for i in p],[r[i] for i in p],den))
  v=allstats(dat)
  for k in keys:null[k].append(v[k]);ge[k]+=v[k]>=obs[k]-1e-14
 pval={k:(1+ge[k])/(1+d['permutation_repetitions']) for k in keys};adj={};largest=0.0
 for j,k in enumerate(sorted(keys,key=pval.__getitem__)):
  largest=max(largest,min(1.0,(len(keys)-j)*pval[k]));adj[k]=largest
 result={'schema':'axiom.r10-position-randomization/v1','fixture_sha256':sh(fixture),'evaluation_sha256':sh(evaluation),'maps':len(data),'tests':len(keys),'permutations':d['permutation_repetitions'],'all_candidates':sum(len(x['candidates']) for x in ev['rows']),'exact_candidates':sum(z['status']=='EXACT' for x in ev['rows'] for z in x['candidates']),'admitted_candidates':sum(z['admitted'] for x in ev['rows'] for z in x['candidates']),'results':[{'ordering':k[0],'metric':str(k[1]),'observed':obs[k],'null_median':statistics.median(null[k]),'null_95th':sorted(null[k])[int(.95*(len(null[k])-1))],'p_one_sided':pval[k],'holm_p':adj[k]} for k in keys]};out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print('analysis',result['exact_candidates'],result['admitted_candidates'],'tests',len(keys),'min Holm',min(adj.values()),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True);a=sub.add_parser('freeze');a.add_argument('repository',type=Path);a.add_argument('out',type=Path);a=sub.add_parser('evaluate');a.add_argument('fixture',type=Path);a.add_argument('out',type=Path);a=sub.add_parser('analyze');a.add_argument('fixture',type=Path);a.add_argument('evaluation',type=Path);a.add_argument('out',type=Path);x=p.parse_args();{'freeze':lambda:freeze(x.repository,x.out),'evaluate':lambda:evaluate(x.fixture,x.out),'analyze':lambda:analyze(x.fixture,x.evaluation,x.out)}[x.cmd]()
