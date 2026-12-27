"""Minimum-depth parity bank and complete-graph matching phase compiler.

A bipartite graph connects nonpivot inputs to private logical-parity pivots.
Degree-completion to a regular bipartite multigraph, followed by perfect
matching removal, gives exactly Δ layers (optimal for these bank edges).
The pair layer K12 has an explicit 11-perfect-matching circle factorization.
Try a small portfolio of parallel anchor subtours within disjoint groups
and matchings across groups, paying exact uncomputation and all idle sites.
"""
from observed_phase import *
def private(masks):return [[q for q in bits(m) if sum((a>>q)&1 for a in masks)==1] for m in masks]
def bank_layers(masks,piv,rng):
 X=sorted(set(q for j,m in enumerate(masks) for q in bits(m^(1<<piv[j]))));n=max(len(X),len(piv))
 real={(X.index(q),j):(q,piv[j]) for j,m in enumerate(masks) for q in bits(m^(1<<piv[j]))}
 E=Counter({k:1 for k in real});dl=Counter();dr=Counter()
 for i,j in E:dl[i]+=1;dr[j]+=1
 D=max(max(dl.values()),max(dr.values()))
 left=[i for i in range(n) for _ in range(D-dl[i])];right=[j for j in range(n) for _ in range(D-dr[j])]
 rng.shuffle(left);rng.shuffle(right)
 for a,b in zip(left,right):E[a,b]+=1
 out=[]
 for color in range(D):
  adj={i:[j for j in range(n) if E[i,j]] for i in range(n)}
  for l in adj.values():rng.shuffle(l)
  mr={}
  def aug(i,seen):
   for j in adj[i]:
    if j in seen:continue
    seen.add(j)
    if j not in mr or aug(mr[j],seen):mr[j]=i;return True
   return False
  order=list(range(n));rng.shuffle(order)
  assert all(aug(i,set()) for i in order)
  layer=[]
  for j,i in sorted(mr.items()):
   if (i,j) in real:
    layer.append(('CX',*real.pop((i,j))))
   E[i,j]-=1
  assert layer # at least one max-degree vertex had only real incidences
  out.append(layer)
 assert not real and not any(E.values())
 return out
def matching_rounds(axes):
 axes=list(axes)
 if len(axes)%2:axes.append(-1)
 out=[]
 for _ in range(len(axes)-1):
  out.append([(axes[i],axes[-1-i]) for i in range(len(axes)//2) if min(axes[i],axes[-1-i])>=0]);axes=[axes[0],axes[-1]]+axes[1:-1]
 assert {tuple(sorted(v)) for l in out for v in l}==set(itertools.combinations(sorted(a for a in axes if a>=0),2))
 return out
def compile_chart(masks,piv,d,rng,groupsize):
 B=bank_layers(masks,piv,rng);axes=list(range(12));rng.shuffle(axes)
 groups=[axes[i:i+groupsize] for i in range(0,12,groupsize)]
 groupix={x:i for i,g in enumerate(groups) for x in g}
 mid=[];mid.append([('P8',piv[i],d[1<<i]) for i in axes])
 # Within each disjoint group use anchor walk; groups run in parallel.
 if groupsize>1:
  parallel=[]
  for g in groups:
   ops=[]
   for i,x in enumerate(g[:-1]):
    for y in g[i+1:]:
     ops.append(('CX',piv[x],piv[y]));ops.append(('P8',piv[y],d[(1<<x)|(1<<y)]))
   ops.extend(('CX',piv[x],piv[y]) for x,y in zip(g,g[1:]))
   parallel.append(schedule(ops,'asap') if ops else [])
  for i in range(max(map(len,parallel))):mid.append([op for L in parallel if i<len(L) for op in L[i]])
 # Between-group X parity extraction P8 and inverse on disjoint pairs.
 # Circle schedule retains all edges; filter edges already handled in groups.
 rr=matching_rounds(axes);rng.shuffle(rr)
 for matches in rr:
  matches=[(a,b) for a,b in matches if groupix[a]!=groupix[b]]
  if not matches:continue
  matches=[(a,b) if rng.getrandbits(1) else (b,a) for a,b in matches]
  C=[('CX',piv[a],piv[b]) for a,b in matches]
  mid.extend((C,[('P8',piv[b],d[(1<<a)|(1<<b)]) for a,b in matches],C))
 return B+mid+B[::-1],len(B),[list(g) for g in groups]
def run():
 c=data();terms=read('results.json')['targets'];masks=[int(next(r['mask'] for r in terms if r['logical_mask']==1<<i)) for i in range(12)];d={r['logical_mask']:r['exponent'] for r in terms};opt=private(masks);assert all(opt)
 seeds=[202701140+i for i in range(6)]
 rows=[];best=None
 for sz in (1,2,3,4,6,12):
  for seed in seeds:
   rng=random.Random(seed);piv=[rng.choice(v) for v in opt];L,bank,g=compile_chart(masks,piv,d,rng,sz)
   ph,rs=signatures(L,c);assert sorted(ph)==sorted(d.items())
   corr,counts,cache=fit(rs,ph,c);prior=classify(rs,ph,c,c.corrections,cache);new=classify(rs,ph,c,corr,cache)
   locs=Counter(r[0][1] for r in rs);n=sum(locs[k]//(15 if k=='CX' else 3) for k in locs)
   for arm in (prior,new):arm['single_fault_equivalent_failure_locations']=float(arm['single_fault_equivalent_failure_locations'])
   score=(new['single_fault_equivalent_failure_locations'],n,seed,sz)
   row={'group_size':sz,'seed':seed,'bank_depth':bank,'groups':g,'pivots':piv,'ticks':len(L),'locations':n,'CX':locs['CX']//15,'P8':locs['P8']//3,'idle':locs['idle']//3,'variants':len(rs),'old':prior,'new':new,'new_syndromes':len(corr)-len(c.corrections)}
   rows.append(row);print(sz,seed,score,flush=True)
   if best is None or score<best[0]:best=(score,row,L,ph,rs,corr)
 score,row,L,ph,rs,corr=best
 B=blocks(c);row['direct_trajectory_checks']=check_direct(L,rs,ph,c,corr,202701142);row['physical_replay']=physical_replay(L,rs,ph,c,corr,B,202701143)
 (HERE/'parallel-decoder.json').write_text(json.dumps({str(s):[str(x),str(z)] for s,(x,z) in corr.items() if s not in c.corrections},sort_keys=True,separators=(',',':'))+'\n')
 (HERE/'parallel-schedule.json').write_text(json.dumps(L,separators=(',',':'))+'\n')
 (HERE/'parallel-receipt.json').write_text(json.dumps({'scope':__doc__,'finite_trials':rows,'selected':row},indent=2)+'\n')
 print('selected',score,row,flush=True)
if __name__=='__main__':run()
