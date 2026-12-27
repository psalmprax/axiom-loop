"""Direct cost-bearing arithmetic coordinate generators, matched shuffled streams.

Fixed candidates and controls frozen prior to cost evaluation. Finite decimal
approximations of irrational constants are integer seed sources only.
"""
import argparse,json,random,hashlib,itertools,math
from decimal import Decimal,localcontext
from pathlib import Path
import position_experiment as p
from axiom_loop.quantum import symbolic_reversible_designer as r6,reversible_designer as local
from apedp_dyn.vqc_batch_verifier import verify_symbolic_reversible_synthesis
SEED=100073701
FAMILIES=('odd','even','prime','power_mod','square','fibonacci','pi','e','phi','sqrt2','gray','natural')

def seq(name,off,count):
 if name=='odd':return [2*j+1 for j in range(off,off+count)]
 if name=='even':return [2*j for j in range(off,off+count)]
 if name=='natural':return list(range(off,off+count))
 if name=='prime':
  vals=[];j=2
  while len(vals)<off+count:
   if p.prime(j):vals.append(j)
   j+=1
  return vals[off:off+count]
 if name=='power_mod':return [pow(2,j,65537) for j in range(off,off+count)]
 if name=='square':return [j*j for j in range(off,off+count)]
 if name=='gray':return [j^(j>>1) for j in range(off,off+count)]
 if name=='fibonacci':
  a,b=1,2;v=[]
  for j in range(off+count):v.append(a);a,b=b,(a+b)%(1<<32)
  return v[off:]
 with localcontext() as c:
  c.prec=80;k={'pi':Decimal('3.14159265358979323846264338327950288419716939937510582097494459230781640628620899'),'e':Decimal(1).exp(),'phi':(Decimal(5).sqrt()+1)/2,'sqrt2':Decimal(2).sqrt()}[name]
  return [int((Decimal(j)*k%1)*Decimal(1<<32)) for j in range(off,off+count)]

def shears(vals,piv,free):
 out=[]
 for k in range(len(vals)//2):
  group=piv if k%2==0 else free
  if len(group)<2:group=free if group==piv else piv
  if len(group)<2:continue
  m=len(group);u=vals[2*k]%m;v=vals[2*k+1]%(m-1);v+=v>=u;out.append([group[u],group[v]])
 return out

def freeze(position_fixture,out):
 d=json.loads(position_fixture.read_text());chosen=[0,1,2,3,8,11];rng=random.Random(SEED);rows=[]
 for idx in chosen:
  x=d['rows'][idx];piv=x['control_positions'];free=x['target_positions'];trials={}
  for j in range(2):
   off=17+idx*31+j*19;count=12
   for name in FAMILIES:
    vals=seq(name,off,count);control=vals[:];rng.shuffle(control);trials.setdefault(name,[]).append({'direct':shears(vals,piv,free),'shuffled':shears(control,piv,free),'integer_stream':vals,'shuffled_stream':control})
   vals=[rng.randrange(1<<32) for _ in range(count)];trials.setdefault('random_gl',[]).append({'direct':shears(vals,piv,free),'integer_stream':vals})
  rows.append({'source_panel_index':idx,'name':x['name'],'n':x['n'],'trials':trials})
 y={'schema':'axiom.r10-direct-arithmetic-fixture/v1','source_fixture_sha256':p.sh(position_fixture),'seed':SEED,'candidate_budget':3,'note':'base unperturbed plus two six-shear direct proposals per family, paired shuffle same values and equal cost-bearing synthesis; fixed random GL control','rows':rows};out.write_text(json.dumps(y,indent=2,sort_keys=True)+'\n');print('direct fixture frozen',p.sh(out),flush=True)

def run(position_fixture,fixture,out):
 d=json.loads(position_fixture.read_text());f=json.loads(fixture.read_text());assert f['source_fixture_sha256']==p.sh(position_fixture);rows=[]
 for item in f['rows']:
  x=d['rows'][item['source_panel_index']];n=x['n'];g=x['source'];pol,_=r6.propagate(n,r6.canonical(n,g));a=r6.vector_coefficients(pol);incm=local.metrics(n,x['incumbent']);C=x['base_columns'];base=p.realization(a,n,x['control_positions'],x['target_positions'],C,pol);bm=local.metrics(n,base);basec=verify_symbolic_reversible_synthesis(n,g,base);results={}
  for name,trials in item['trials'].items():
   result={}
   for arm in ('direct','shuffled') if name!='random_gl' else ('direct',):
    attempts=[{'status':'EXACT','metrics':bm,'certificate':basec,'shears':[],'gates':base}]
    for t in trials:
     cols=C[:]
     for u,v in t[arm]:cols[u]^=cols[v]
     try:
      c=p.realization(a,n,x['control_positions'],x['target_positions'],cols,pol);m=local.metrics(n,c);cert=verify_symbolic_reversible_synthesis(n,g,c);attempts.append({'status':'EXACT','metrics':m,'certificate':cert,'shears':t[arm],'gates':c})
     except (ValueError,r6.SymbolicLimit) as e:attempts.append({'status':'REJECTED','reason':str(e),'shears':t[arm]})
    valid=[z['metrics']['weighted_cost'] for z in attempts if z['status']=='EXACT' and z['metrics']['ccx']<=incm['ccx']];best=min([incm['weighted_cost']]+valid);result[arm]={'retained_weighted_cost':best,'attempts':attempts}
   results[name]=result
  rows.append({'name':x['name'],'n':n,'incumbent_metrics':incm,'base_metrics':bm,'families':results});print(x['name'],{k:v['direct']['retained_weighted_cost'] for k,v in results.items()},flush=True)
  out.write_text(json.dumps({'schema':'axiom.r10-direct-arithmetic-results/v1','fixture_sha256':p.sh(fixture),'rows':rows},indent=2,sort_keys=True)+'\n')
 # Exact paired sign flip comparison (small n, exploratory), Holm across
 # all 12 predetermined arithmetic stream vs own shuffled-stream tests.
 summaries={};inc=sum(x['incumbent_metrics']['weighted_cost'] for x in rows)
 for name in FAMILIES:
  a=[x['families'][name]['direct']['retained_weighted_cost'] for x in rows];b=[x['families'][name]['shuffled']['retained_weighted_cost'] for x in rows];delta=[y-x for x,y in zip(a,b)];obs=sum(delta);null=[sum(v*s for v,s in zip(delta,sign)) for sign in itertools.product((-1,1),repeat=len(delta))];summaries[name]={'direct_total':sum(a),'shuffled_total':sum(b),'incumbent_total':inc,'direct_strict_wins':sum(x<r['incumbent_metrics']['weighted_cost'] for x,r in zip(a,rows)),'paired_direct_minus_shuffle_gain':obs,'p_one_sided_exact_signflip':sum(v>=obs for v in null)/len(null)}
 adj=0.0
 for j,k in enumerate(sorted(summaries,key=lambda k:summaries[k]['p_one_sided_exact_signflip'])):adj=max(adj,min(1.0,(len(summaries)-j)*summaries[k]['p_one_sided_exact_signflip']));summaries[k]['holm_p']=adj
 summaries['random_gl']={'direct_total':sum(x['families']['random_gl']['direct']['retained_weighted_cost'] for x in rows),'incumbent_total':inc}
 out.write_text(json.dumps({'schema':'axiom.r10-direct-arithmetic-results/v1','fixture_sha256':p.sh(fixture),'rows':rows,'summary':summaries},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 a=argparse.ArgumentParser();sub=a.add_subparsers(dest='cmd',required=True);f=sub.add_parser('freeze');f.add_argument('position_fixture',type=Path);f.add_argument('out',type=Path);f=sub.add_parser('run');f.add_argument('position_fixture',type=Path);f.add_argument('fixture',type=Path);f.add_argument('out',type=Path);x=a.parse_args();freeze(x.position_fixture,x.out) if x.cmd=='freeze' else run(x.position_fixture,x.fixture,x.out)
