"""Production batch CPU budget, fresh family-holdout after single-call dev rejection."""
import json,math,random,hashlib
from pathlib import Path
from bench_r18_cpu_ood import tasks,cpu,MODES,execute,dsl,menu,select,compare
from axiom_loop.investigation.bridge import engine,propose
ALLOW=65_000
SEEDS={'dev':582101,'test_a':582102,'test_b':582103}
BATCH=8
def solve_batch(exe,cases,name,width,us):
 start=cpu();data=[(c[0],c[1]) for c in cases]
 reports=propose(exe,data,width=width,depth=max(c[6] for c in cases),budget=6000000,mode=MODES[name],cpu_us=us)
 answers=[];labels=[];queries=[];steps=[];repairs=[]
 for i,(r,c) in enumerate(zip(reports,cases)):
  xs,ys,p,judge,seed,key,length,fam=c
  def oracle(q):
   assert q not in judge
   v=dsl.run(p,list(q));assert execute(p,q)==v;return v
  # Each batch is depth-homogeneous. All answers still replay against actual task bounds.
  assert all(len(q)<=length for q in r['fits'])
  s=select(xs,ys,r['fits'],oracle,seed=seed);a=s['answer'];l=list(s['labels']);answers.append(a);steps.append(r['steps'])
  if name=='repair' and a is None:
   if not l:l=[(q,None if (v:=oracle(q)) is None else tuple(v)) for q in menu(seed,exclude=xs)[3]]
   valid=[(q,list(v)) for q,v in l if v is not None]
   if valid:
    keep=sorted(range(5),key=lambda j:(-len(set(ys[j])),-len(ys[j]),j))[:5-len(valid)]
    req=([xs[j] for j in keep]+[q for q,v in valid],[ys[j] for j in keep]+[v for q,v in valid])
    repairs.append((i,req))
  labels.append(l);queries.append(len(l))
 if repairs:
  # Total CPU budget shared across this actual batch. Reserve 8ms per
  # repair for process setup, Python replay and possible overshoot.
  remaining=int((ALLOW*len(cases)-(cpu()-start)-8000*len(repairs))/len(repairs))
  if remaining>=1000:
   rr=propose(exe,[q for _,q in repairs],width=width,depth=cases[0][6],budget=6000000,mode=7,cpu_us=min(remaining,ALLOW))
   for (i,_),r in zip(repairs,rr):
    xs,ys,p,judge,seed,key,length,fam=cases[i];steps[i]+=r['steps']
    for a in r['fits']:
     if all(dsl.run(a,list(x))==y and execute(a,x)==y for x,y in zip(xs,ys)) and all((None if (v:=dsl.run(a,list(q))) is None else tuple(v))==u for q,u in labels[i]):answers[i]=a;break
 for i,a in enumerate(answers):
  xs,ys,p,judge,seed,key,length,fam=cases[i]
  if a is not None:
   assert len(a)<=length and all(dsl.run(a,list(x))==y and execute(a,x)==y for x,y in zip(xs,ys))
   assert all((None if (v:=dsl.run(a,list(q))) is None else tuple(v))==u for q,u in labels[i])
 elapsed=cpu()-start
 # Judge strictly separate from solver and timing.
 rows=[]
 for i,(a,c) in enumerate(zip(answers,cases)):
  xs,ys,p,judge,seed,key,length,fam=c
  ok=bool(a is not None and all(dsl.run(a,list(q))==dsl.run(p,list(q))==execute(a,q) for q in judge))
  rows.append({'key':key,'length':length,'family':fam,'solved':int(ok),'returned':int(a is not None),'queries':queries[i],'steps':steps[i]})
 return rows,elapsed
def evaluate(exe,cases,name,width,us):
 rows=[];cost=0;blocks=[]
 for d in (8,14):
  c=[t for t in cases if t[6]==d]
  for i in range(0,len(c),BATCH):
   r,t=solve_batch(exe,c[i:i+BATCH],name,width,us);rows.extend(r);cost+=t;blocks.append({'tasks':len(r),'cpu_us':t})
 order={c[5]:i for i,c in enumerate(cases)};rows.sort(key=lambda r:order[r['key']])
 return {'rows':rows,'strict':sum(r['solved'] for r in rows),'returned':sum(r['returned'] for r in rows),'queries':sum(r['queries'] for r in rows),'steps':sum(r['steps'] for r in rows),'cpu_us':cost,'mean_cpu_us':cost/len(rows),'budget_us':ALLOW*len(rows),'blocks':blocks,'within_cpu':cost<=ALLOW*len(rows)}
def run(out):
 out=Path(out);out.mkdir(exist_ok=True,parents=True)
 dev=tasks(SEEDS['dev'],32,None)
 prereg={'allowance_us_per_task_aggregate':ALLOW,'batch':BATCH,'dev_seed':SEEDS['dev'],'heldout_seeds':[SEEDS['test_a'],SEEDS['test_b']],'family_forced_ops':[21,23],'test_tasks_per_panel_family':32,'baseline_modes':['plain','diverse','incumbent','random'],'candidate_modes':['geometry','repair'],'configs':[[192,18000],[640,18000],[640,35000]],'repair_initial_native_us':[(192,12000),(640,12000),(640,22000)],'criterion':'candidate strictly improves paired exact p<=.05, no negative panel/family, <=1.05 baseline CPU and both within aggregate allowance; all six modes frozen before holdout'}
 (out/'preregistration.json').write_text(json.dumps(prereg,indent=2)+'\n')
 board={};selected={}
 with engine() as exe:
  for name in MODES:
   trials=[]
   for width,us in (prereg['repair_initial_native_us'] if name=='repair' else prereg['configs']):
    v=evaluate(exe,dev,name,width,us);v.update(width=width,native_us=us);trials.append(v);print('dev',name,width,us,v['strict'],round(v['mean_cpu_us']),v['within_cpu'],flush=True)
   board[name]=trials;valid=[v for v in trials if v['within_cpu']]
   best=max(valid,key=lambda v:(v['strict'],v['mean_cpu_us'])) if valid else min(trials,key=lambda v:v['mean_cpu_us'])
   selected[name]={'width':best['width'],'native_us':best['native_us'],'dev_strict':best['strict'],'dev_mean_cpu_us':best['mean_cpu_us'],'dev_within_cpu':best['within_cpu']}
  baseline=max(prereg['baseline_modes'],key=lambda n:(selected[n]['dev_within_cpu'],selected[n]['dev_strict'],selected[n]['dev_mean_cpu_us']))
  candidate=max(prereg['candidate_modes'],key=lambda n:(selected[n]['dev_within_cpu'],selected[n]['dev_strict'],selected[n]['dev_mean_cpu_us']))
  selection={'configs':selected,'baseline':baseline,'candidate':candidate};(out/'selection.json').write_text(json.dumps(selection,indent=2)+'\n')
  test={};flat={n:[] for n in MODES};cpu_total={n:0 for n in MODES}
  for pi,panel in enumerate(('test_a','test_b')):
   for fi,fam in enumerate((21,23)):
    cases=tasks(SEEDS[panel]+fam*100,32,fam);key=f'{panel}:{fam}';test[key]={};names=list(MODES);rot=(pi*2+fi)%len(names)
    for n in names[rot:]+names[:rot]:
     cfg=selected[n];v=evaluate(exe,cases,n,cfg['width'],cfg['native_us']);test[key][n]=v;flat[n].extend(v['rows']);cpu_total[n]+=v['cpu_us']
    print(key,{n:(v['strict'],round(v['mean_cpu_us'])) for n,v in test[key].items()},flush=True)
  totals={n:{'tasks':len(r),'strict':sum(x['solved'] for x in r),'returned':sum(x['returned'] for x in r),'queries':sum(x['queries'] for x in r),'mean_cpu_us':cpu_total[n]/len(r),'within_cpu':cpu_total[n]<=ALLOW*len(r)} for n,r in flat.items()}
  pair=compare(flat[candidate],flat[baseline]);panels={k:compare(v[candidate]['rows'],v[baseline]['rows']) for k,v in test.items()}
  admit=(pair['gained']>pair['lost'] and pair['p_two_sided']<=.05 and all(v['gained']>=v['lost'] for v in panels.values()) and totals[candidate]['mean_cpu_us']<=1.05*totals[baseline]['mean_cpu_us'] and totals[candidate]['within_cpu'] and totals[baseline]['within_cpu'])
  report={'scope':'synthetic program generator with actual pinned independent DSL; real CPU-time batch search; no broad STEM claim','preregistration':prereg,'development':board,'selection':selection,'test':test,'totals':totals,'paired':pair,'panels':panels,'admitted':admit}
  (out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n');print('FINAL',baseline,candidate,pair,totals,'admit',admit,flush=True)
if __name__=='__main__':
 import sys;run(sys.argv[1])
