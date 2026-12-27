"""Proof-producing one-fault terminal postselection for physical local
diagonal gadgets (support <=3). Compress full CSS detection checks via
exact low-weight error coverage, not decoder oracle."""
from streamed import chosen_local,events,loc_resources
from protected_injection import *
import numpy as np
@lru_cache(None)
def error_masks():
 return np.array([sum(1<<q for q in t) for w in (1,2,3) for t in combinations(range(64),w)],dtype=np.uint64)
def exact_finish(rows,uncovered,rng):
 k=len(rows)
 eq=[sum(parity(int(e),m)<<j for j,m in enumerate(rows))|(1<<k) for e in uncovered]
 r=0;piv=[]
 for j in range(k):
  idx=next((i for i in range(r,len(eq)) if eq[i]>>j&1),None)
  if idx is None:continue
  eq[idx],eq[r]=eq[r],eq[idx]
  for i in range(len(eq)):
   if i!=r and eq[i]>>j&1:eq[i]^=eq[r]
  r+=1;piv.append(j)
 if any(v==(1<<k) for v in eq[r:]):return None
 free=[j for j in range(k) if j not in piv];best=None
 for _ in range(48):
  u=sum(rng.getrandbits(1)<<j for j in free)
  for v,j in zip(eq,piv):
   if parity(u,v)^((v>>k)&1):u^=1<<j
  m=xorrows(u,rows);assert all(parity(int(e),m) for e in uncovered)
  score=(m.bit_count(),m,u)
  if best is None or score<best:best=score
 return best[1:]
def cost(rows,axis):
 checks=[(axis,m,'S') for m in rows]
 R,t,cx,anc=loc_resources(checks,64)
 return {'locations':sum(R.values()),'ticks':t,'CX_CZ':cx,'peak_wires':64+anc,'locations_by_type':dict(R)}
def certify(rows,cover):
 E=error_masks();assert len(E)==43744
 unclear=E.copy()
 for m in cover:unclear=unclear[np.bitwise_count(unclear&np.uint64(m))%2==0]
 assert not len(unclear)
 for m in cover:
  b,p=rref(rows);v=m
  for x,j in zip(b,p):
   if v>>j&1:v^=x
  assert v==0
 return len(E)
def greedy(rows,axis,seed,limit,mode):
 rng=random.Random(seed);d=len(rows);candidate={1<<j for j in range(d)}
 if mode!='basis':
  candidate.update((1<<i)|(1<<j) for i,j in combinations(range(d),2))
  for _ in range(1400):
   if rng.randrange(3)==0 and d>=3:cc=sum(1<<q for q in rng.sample(range(d),3))
   else:cc=rng.randrange(1,1<<d)
   candidate.add(cc)
 opts=[(xorrows(v,rows),v) for v in candidate];opts=[(m,v) for m,v in opts if m.bit_count()<=limit]
 # Ensure full basis admitted regardless limit.
 opts=list(set(opts+[(m,1<<i) for i,m in enumerate(rows)]));opts.sort()
 V=np.array([m for m,v in opts],dtype=np.uint64);W=np.bitwise_count(V)
 # Weighted detector coverage greedily minimizes estimated resource count.
 # Actual exact physical branch/store cost evaluated for whole candidate.
 burden=1+W/(64 if mode=='count' else 24)
 left=error_masks();chosen=[];used=[]
 while len(left):
  if len(left)<=192:
   z=exact_finish(rows,left,rng)
   if z is not None and z[0].bit_count()<=max(limit,18):
    chosen.append(z[0]);used.append(z[1]);break
  cal=[]
  for a in range(0,len(V),64):
   vv=V[a:a+64,None];score=np.count_nonzero(np.bitwise_count(vv&left)%2,axis=1)
   cal.extend(score.tolist())
  j=max(range(len(opts)),key=lambda i:(cal[i]/burden[i],cal[i],-int(W[i]),-opts[i][0]))
  assert cal[j]>0;chosen.append(opts[j][0]);used.append(opts[j][1]);left=left[np.bitwise_count(left&V[j])%2==0]
 # Remove redundant rows if possible.
 for i in range(len(chosen)-1,-1,-1):
  cand=chosen[:i]+chosen[i+1:];left=error_masks()
  for m in cand:left=left[np.bitwise_count(left&np.uint64(m))%2==0]
  if not len(left):chosen=cand;used=used[:i]+used[i+1:]
 certify(rows,chosen)
 return chosen,used
def terminal_census(xcheck,zcheck):
 checks=[('Z',m,'S') for m in zcheck]+[('X',m,'S') for m in xcheck]
 N=64;Xcols=[comm_report(1<<q,0,checks) for q in range(N)];Zcols=[comm_report(0,1<<q,checks) for q in range(N)]
 def syn(x,z):return reduce(operator.xor,(Xcols[q] for q in bits(x)),0)^reduce(operator.xor,(Zcols[q] for q in bits(z)),0)
 h=Counter();kind=defaultdict(Counter)
 for i,C in enumerate(checks):
  sfx=((1<<len(checks))-1)^((1<<(i+1))-1)
  for x,z,flag,s,q,n in events(C,N):
   reports=(syn(x,z)&sfx)|(s<<i)
   if flag:cls='reject_flag'
   elif reports:cls='reject_syndrome'
   elif (x|z).bit_count()<=1:cls='accepted_contained'
   else:cls='accepted_bad'
   assert cls!='accepted_bad'
   h[cls]+=n;kind[q][cls]+=n
 R,t,cx,anc=loc_resources(checks,N);branches=sum((15 if q=='two' else 1 if q=='readout' else 3)*v for q,v in R.items())
 assert sum(h.values())==branches
 return {'checks':checks,'locations':sum(R.values()),'ticks':t,'CX_CZ':cx,'peak_wires':64+anc,'locations_by_type':dict(R),'branches':branches,'outcomes':dict(h),'accepted_uncontained':0,'by_kind':{q:dict(v) for q,v in kind.items()}}
def run():
 sx,sz,_=frozen_data();out={'scope':__doc__,'axes':{}}
 for axis,rows in [('X',sx),('Z',sz)]:
  E=error_masks();left=E
  for m in rows:left=left[np.bitwise_count(left&np.uint64(m))%2==0]
  assert not len(left),(axis,left)
  old=cost(rows,axis);board=[]
  # fixed small finite trial budget; all selected candidates rechecked.
  for seed,limit,mode in [(2721,18,'basis'),(2722,24,'weighted'),(2723,32,'weighted'),(2724,48,'weighted'),(2725,64,'count')]:
   masks,coeff=greedy(rows,axis,seed,limit,mode);r=cost(masks,axis);board.append((r['locations'],len(masks),seed,masks,coeff,r));print(axis,seed,len(masks),r,flush=True)
  best=min(board,key=lambda v:v[:3]);out['axes'][axis]={'baseline':old,'baseline_checks':len(rows),'selected_masks':best[3],'selected_coefficients':best[4],'selected_resources':best[5],'detected_supports':certify(rows,best[3]),'trials':[{'seed':v[2],'checks':v[1],'resources':v[5]} for v in board]}
 x=out['axes']['X']['selected_masks'];z=out['axes']['Z']['selected_masks']
 out['selected_terminal']=terminal_census(x,z);out['full_basis_terminal']=terminal_census(sx,sz)
 out['reduction']=1-out['selected_terminal']['locations']/out['full_basis_terminal']['locations']
 (HERE/'detector-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print('selected',out['selected_terminal']['locations'],out['selected_terminal']['branches'],'reduction',out['reduction'],flush=True)
if __name__=='__main__':run()
