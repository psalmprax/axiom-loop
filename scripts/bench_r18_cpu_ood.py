"""Bounded policy search on pinned actual LOOP bridge; CPU-deadline OOD.
Development excludes rotate and difference. Candidate must beat strongest
development-selected incumbent on two independent hidden-family panels.
"""
import json,random,resource,time,math,itertools,hashlib
from pathlib import Path
import dsl
from axiom_loop.research.verify import execute
from axiom_loop.investigation.bridge import engine,propose
from axiom_loop.investigation.pool_selection import select
from axiom_loop.investigation.requery import menu
ALLOW=60_000 # microseconds per task, inclusive child + caller search/selection CPU
SEED_PLAN={'dev':581901,'test_a':581902,'test_b':581903}
MODES={'plain':0,'diverse':4,'incumbent':7,'geometry':8,'random':9,'repair':7}
HIDDEN={21,23}
def cpu():
 r=resource.getrusage(resource.RUSAGE_CHILDREN)
 return time.process_time_ns()/1000+1e6*(r.ru_utime+r.ru_stime)
def tasks(seed,n,family):
 rng=random.Random(seed);allowed=[x for x in range(24) if x not in HIDDEN];seen=set()
 def row():return tuple(rng.randint(-9,9) for _ in range(rng.randint(6,9)))
 out=[]
 for i in range(n):
  length=(8,14)[i%2]
  for attempt in range(100000):
   p=[rng.choice(allowed) for _ in range(length)]
   position=rng.randrange(length)
   if family is not None:p[position]=family
   xs=[row() for _ in range(5)]
   if len(set(xs))!=5:continue
   ys=[dsl.run(p,list(x)) for x in xs]
   if None in ys or sum(map(bool,ys))<4 or sum(map(len,ys))<6 or len(set(map(tuple,ys)))<3 or max(abs(v) for y in ys for v in y)>999 or [tuple(y) for y in ys]==xs:continue
   key=hashlib.sha256(repr((xs,ys)).encode()).hexdigest()
   if key in seen:continue
   qseed=seed*1000+i;exclude=set(xs)|{q for group in menu(qseed,exclude=xs) for q in group};judge=[]
   while len(judge)<69:
    q=row()
    if q in exclude or q in judge or dsl.run(p,list(q)) is None:continue
    judge.append(q)
   if family is not None:
    ablated=p[:position]+p[position+1:]
    if sum(dsl.run(p,list(q))!=dsl.run(ablated,list(q)) for q in judge)<8:continue
   assert all(execute(p,x)==y for x,y in zip(xs,ys))
   seen.add(key);out.append((xs,ys,p,judge,qseed,key,length,family));break
  else:raise RuntimeError('generator exhausted')
 return out
def solve_one(exe,case,name,width,frac):
 xs,ys,p,judge,seed,key,length,family=case;start=cpu();steps=queries=0;candidate=None
 def oracle(q):
  if q in judge:raise RuntimeError('judge leakage')
  v=dsl.run(p,list(q));assert execute(p,q)==v
  return v
 # Hard per-task measured CPU deadline: native cap plus external end-to-end admission.
 r=propose(exe,[(xs,ys)],width=width,depth=length,budget=6000000,mode=MODES[name],cpu_us=max(1000,int(ALLOW*frac)))[0];steps+=r['steps']
 s=select(xs,ys,r['fits'],oracle,seed=seed);candidate=s['answer'];labels=list(s['labels']);queries=len(labels)
 if name=='repair' and candidate is None:
  if not labels:
   labels=[(q,None if (v:=oracle(q)) is None else tuple(v)) for q in menu(seed,exclude=xs)[3]];queries=len(labels)
  valid=[(q,list(v)) for q,v in labels if v is not None]
  remain=int(ALLOW-(cpu()-start)-6000)
  if valid and remain>=1000:
   keep=sorted(range(5),key=lambda j:(-len(set(ys[j])),-len(ys[j]),j))[:5-len(valid)]
   req=([xs[j] for j in keep]+[q for q,v in valid],[ys[j] for j in keep]+[v for q,v in valid])
   r2=propose(exe,[req],width=width,depth=length,budget=6000000,mode=7,cpu_us=remain)[0];steps+=r2['steps']
   for a in r2['fits']:
    if all(dsl.run(a,list(x))==y for x,y in zip(xs,ys)) and all((None if (v:=dsl.run(a,list(q))) is None else tuple(v))==u for q,u in labels):
     candidate=a;break
 if candidate is not None:
  assert all(dsl.run(candidate,list(x))==y and execute(candidate,x)==y for x,y in zip(xs,ys))
  assert all((None if (v:=dsl.run(candidate,list(q))) is None else tuple(v))==u for q,u in labels)
 elapsed=cpu()-start;on_time=elapsed<=ALLOW
 # Independent hidden judge runs only after solver budget is closed.
 exact=bool(candidate is not None and all(dsl.run(candidate,list(q))==dsl.run(p,list(q))==execute(candidate,q) for q in judge))
 return {'key':key,'length':length,'family':family,'cpu_us':elapsed,'timeout':not on_time,'solved':int(exact and on_time),'strict_ignoring_timeout':int(exact),'returned':int(candidate is not None and on_time),'queries':queries,'steps':steps}
def aggregate(rows):
 return {'tasks':len(rows),'strict':sum(r['solved'] for r in rows),'strict_ignoring_timeout':sum(r['strict_ignoring_timeout'] for r in rows),'returned':sum(r['returned'] for r in rows),'timeouts':sum(r['timeout'] for r in rows),'mean_cpu_us':sum(r['cpu_us'] for r in rows)/len(rows),'queries':sum(r['queries'] for r in rows),'steps':sum(r['steps'] for r in rows)}
def compare(a,b):
 w=sum(x['solved']>y['solved'] for x,y in zip(a,b));l=sum(x['solved']<y['solved'] for x,y in zip(a,b));n=w+l
 p=min(1.,2*sum(math.comb(n,k) for k in range(min(w,l)+1))/2**n) if n else 1.
 return {'gained':w,'lost':l,'p_two_sided':p}
def run(out):
 out=Path(out);out.mkdir(exist_ok=True,parents=True)
 dev=tasks(SEED_PLAN['dev'],24,None)
 prereg={'allowance_us':ALLOW,'development_seed':SEED_PLAN['dev'],'development_excluded_ops':sorted(HIDDEN),'test_seeds':[SEED_PLAN['test_a'],SEED_PLAN['test_b']],'family_forced_ops':sorted(HIDDEN),'test_tasks_per_panel_family':24,'baseline_modes':['plain','diverse','incumbent','random'],'candidate_modes':['geometry','repair'],'criterion':'strict accepted within CPU allowance; promote only positive paired gain p<=.05, no loss per panel/family and <=1.05 incumbent mean CPU','widths':[192,640],'native_fractions':[.72,.44],'query_cap':2,'pinned_nnps':'128ef705dcb04acdaa6ebc88e61ed1a478aacb33'}
 (out/'preregistration.json').write_text(json.dumps(prereg,indent=2)+'\n')
 board={};selected={}
 with engine() as exe:
  for name in MODES:
   trials=[]
   for width in (192,640):
    frac=.44 if name=='repair' else .72
    rows=[solve_one(exe,t,name,width,frac) for t in dev];v={'width':width,'native_fraction':frac,**aggregate(rows),'rows':rows};trials.append(v);print('dev',name,width,v['strict'],round(v['mean_cpu_us']),flush=True)
   board[name]=trials;best=max(trials,key=lambda v:(v['strict'],-v['mean_cpu_us']));selected[name]={'width':best['width'],'frac':best['native_fraction'],'dev_strict':best['strict'],'dev_mean_cpu_us':best['mean_cpu_us']}
  baseline=max(prereg['baseline_modes'],key=lambda n:(selected[n]['dev_strict'],-selected[n]['dev_mean_cpu_us']))
  candidate=max(prereg['candidate_modes'],key=lambda n:(selected[n]['dev_strict'],-selected[n]['dev_mean_cpu_us']))
  selection={'configs':selected,'baseline':baseline,'candidate':candidate};(out/'selection.json').write_text(json.dumps(selection,indent=2)+'\n')
  test={};flat={n:[] for n in MODES}
  # Selection frozen before any OOD task draw.
  for panel in ('test_a','test_b'):
   for fam in (21,23):
    cases=tasks(SEED_PLAN[panel]+fam*100,24,fam);key=f'{panel}:{fam}';test[key]={n:[] for n in MODES}
    for i,c in enumerate(cases):
     names=list(MODES);names=names[i%len(names):]+names[:i%len(names)]
     for n in names:
      cfg=selected[n];test[key][n].append(solve_one(exe,c,n,cfg['width'],cfg['frac']))
    for n in MODES:flat[n].extend(test[key][n])
    print(key,{n:aggregate(r)['strict'] for n,r in test[key].items()},flush=True)
  totals={n:aggregate(v) for n,v in flat.items()};pair=compare(flat[candidate],flat[baseline]);panels={k:{'metrics':{n:aggregate(v) for n,v in vals.items()},'paired':compare(vals[candidate],vals[baseline])} for k,vals in test.items()}
  admit=(pair['gained']>pair['lost'] and pair['p_two_sided']<=.05 and all(v['paired']['gained']>=v['paired']['lost'] for v in panels.values()) and totals[candidate]['mean_cpu_us']<=1.05*totals[baseline]['mean_cpu_us'])
  report={'scope':'synthetic, family-held-out tasks on actual pinned project DSL; not broad STEM or universal advantage','preregistration':prereg,'development':board,'selection':selection,'test_rows':test,'totals':totals,'paired':pair,'panels':panels,'admitted':admit}
  (out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n');print('FINAL',baseline,candidate,pair,totals,'admit',admit,flush=True)
if __name__=='__main__':
 import sys;run(sys.argv[1])
