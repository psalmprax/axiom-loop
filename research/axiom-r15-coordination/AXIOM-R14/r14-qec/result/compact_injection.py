"""Tailored resource-state fault-obstruction checks and CSS single-error
cover detection. End-to-end postselected protected injection, not a threshold."""
from protected_injection import *
def encoding_independent_census(L):
 """Literal forward simulation of every encoder location Pauli branch."""
 h=Counter();N=15
 for i,l in enumerate(L):
  used={q for op,*v in l for q in v}
  locs=[('idle',q) for q in set(range(N))-used]
  locs.extend(('two' if op=='CX' else 'prep' if op=='P0' else 'single',*v) for op,*v in l)
  for kind,*q in locs:
   a=q[0]
   for p in range(1,16 if kind=='two' else 4):
    if kind=='two':
     b=q[1];s,t=divmod(p,4);x=((s&1)<<a)|((t&1)<<b);z=((s>>1)<<a)|((t>>1)<<b)
    else:x=(p&1)<<a;z=(p>>1)<<a
    for layer in L[i+1:]:
     for op,*v in layer:
      a0=v[0]
      if op=='CX':
       b=v[1]
       if x>>a0&1:x^=1<<b
       if z>>b&1:z^=1<<a0
      elif op=='H':
       if (x>>a0^z>>a0)&1:x^=1<<a0;z^=1<<a0
      else:x&=~(1<<a0);z&=~(1<<a0)
    h[(x<<64,z<<64,kind)]+=1
  for q in range(64):
   for x,z in ((1<<q,0),(0,1<<q),(1<<q,1<<q)):h[(x,z,'idle')]+=1
 return h
def resource_checks():
 sx,sz,lx,lz=code();L=encoder(sx+[lx]);h,locations=encoding_faults(L)
 assert h==encoding_independent_census(L)
 state=[('X',a<<64,'S') for a in sx+[lx]]+[('Z',a<<64,'S') for a in sz]
 representatives={0:(0,0)}
 for q in range(64,79):
  for x,z in ((1<<q,0),(0,1<<q),(1<<q,1<<q)):representatives[comm_report(x,z,state)]=(x,z)
 bad=sorted({comm_report(x,z,state) for x,z,k in h if comm_report(x,z,state) not in representatives})
 targets=(1<<len(bad))-1;options=[]
 for axis,rows,shift in (('X',sx+[lx],0),('Z',sz,5)):
  for k in range(1,1<<len(rows)):
   mask=xorrows(k,rows)<<64;v=sum(parity(k<<shift,q)<<i for i,q in enumerate(bad))
   if v:
    _,res=local(mask.bit_count(),axis,'best');cost=sum(res['locations'].values())+(79-mask.bit_count())*res['ticks']
    options.append((axis,mask,v,cost))
 left=targets;chosen=[]
 while left:
  a,m,v,c=min(options,key=lambda row:(-(left&row[2]).bit_count()/row[3],row[3],row[0],row[1]))
  assert left&v;chosen.append((a,m,v,c));left&=~v
 for i in range(len(chosen)-1,-1,-1):
  rest=chosen[:i]+chosen[i+1:]
  if reduce(operator.or_,(z[2] for z in rest),0)==targets:chosen=rest
 checks=[(a,m,'S') for a,m,v,c in chosen]
 assert all(comm_report(x,z,checks) or comm_report(x,z,state) in representatives for x,z,k in h)
 return checks,state,representatives,L,h,locations,len(bad)
def solve_ones(rows,sites,rng):
 k=len(rows);eq=[sum(((m>>q)&1)<<i for i,m in enumerate(rows))|(1<<k) for q in sites]
 r=0;piv=[]
 for j in range(k):
  idx=next((i for i in range(r,len(eq)) if eq[i]>>j&1),None)
  if idx is None:continue
  eq[idx],eq[r]=eq[r],eq[idx]
  for i in range(len(eq)):
   if i!=r and eq[i]>>j&1:eq[i]^=eq[r]
  r+=1;piv.append(j)
 if any(v==(1<<k) for v in eq[r:]):return None
 free=[j for j in range(k) if j not in piv]
 best=None
 for _ in range(12):
  u=sum(rng.getrandbits(1)<<j for j in free)
  for v,j in zip(eq,piv):
   if parity(u,v)^((v>>k)&1):u^=1<<j
  m=xorrows(u,rows)
  assert all(m>>q&1 for q in sites)
  if best is None or m.bit_count()<best.bit_count():best=m
 return best
def cover(rows,n,seed):
 full=(1<<n)-1;rng=random.Random(seed);candidate=set(rows)
 if len(rows)<=14:candidate.update(xorrows(i,rows) for i in range(1,1<<len(rows)))
 else:
  candidate.update(xorrows(rng.randrange(1,1<<len(rows)),rows) for _ in range(4000))
 if full in candidate:return [full]
 # First try exact two-mask cover via linear constrained solutions.
 best=None
 for m in sorted(candidate,key=lambda m:(-m.bit_count(),m))[:256]:
  z=solve_ones(rows,list(bits(full^m)),rng)
  if z is None:continue
  assert m|z==full
  score=(max(m.bit_count(),z.bit_count()),m.bit_count()+z.bit_count(),m,z)
  if best is None or score<best:best=score
 if best is not None:return list(best[2:])
 covered=0;out=[]
 while covered!=full:
  m=max(candidate,key=lambda m:((m&~covered).bit_count(),-m.bit_count(),-m))
  assert m&~covered;out.append(m);covered|=m
 return out
def combined_cover():
 sx,sz,_=frozen_data();rx,rz,lx,lz=code();out=[];detail={}
 for axis,D,A in (('X',sx,rx),('Z',sz,rz)):
  c=cover(D,64,87291+int(axis=='Z'));a=cover(A,15,87292+int(axis=='Z'))
  # Keep individual RM masks plus at most one data mask per gadget.
  # Pair largest data with smallest resource to minimize max width.
  c.sort(key=lambda m:-m.bit_count());a.sort(key=int.bit_count);n=max(len(c),len(a))
  v=[(c[i] if i<len(c) else 0)|((a[i] if i<len(a) else 0)<<64) for i in range(n)]
  assert reduce(operator.or_,v)==(1<<79)-1
  out.extend((axis,m,'S') for m in v)
  detail[axis]={'data_masks':c,'resource_masks':a,'joint_cover_masks':v}
 return out,detail
def compact_census():
 pre,state,reps,L,h,locs0,badn=resource_checks();cover_checks,detail=combined_cover()
 report={'scope':__doc__,'ideal_checks':verify_rules(),'targeted_pre_checks':pre,'pre_bad_state_cosets':badn,'state_syndrome_representatives':len(reps),'encoder_independent_full_branch_replay':sum(h.values()),'coverage_checks':cover_checks,'coverage_detail':detail,'arms':[]}
 sx,sz,terms=frozen_data();rx,rz,lx,lz=code()
 # Pre-targeted fault census invariant over all logical phase masks.
 pre_r,accepted=check_census(pre,79,'pre','best');assert not pre_r['bad']
 for w in sorted(set(r['mask'].bit_count() for r in terms)):
  tt=next(r for r in terms if r['mask'].bit_count()==w);m=tt['mask'];J=('Z',m|(lz<<64),'J')
  post=[J,J]+cover_checks
  # The observed checks are all commuting with logical joint parity.
  for a,v,_ in cover_checks:assert not (a=='X' and parity(v,J[1]))
  assert all(comm_report(v[0],v[1],cover_checks) for q in range(79) for v in ((1<<q,0),(0,1<<q),(1<<q,1<<q)))
  counts=Counter();kind=defaultdict(Counter)
  for (x,z,k),n in h.items():
   if comm_report(x,z,pre):d='reject_pre_syndrome'
   else:
    lab=comm_report(x,z,state);assert lab in reps
    # Resource reduced modulo complete |+_L> state stabilizer to identity
    # or one-site Pauli; data idle unchanged. Clean end cover rejects
    # every nonidentity one-site constituent, even after transversal phase.
    u,v=reps[lab]
    d='reject_post_syndrome' if (u|v)|((x|z)&((1<<64)-1)) else 'accepted_exact'
   counts[d]+=n;kind[k][d]+=n
  for x,z,k,n in accepted:
   d='reject_post_syndrome' if x|z else 'accepted_exact';counts[d]+=n;kind[k][d]+=n
  for k,vals in pre_r['by_kind'].items():
   for d,n in vals.items():
    if d.startswith('reject'):counts[d]+=n;kind[k][d]+=n
  post_r,_=check_census(post,79,'post','best')
  assert post_r['bad']==0,post_r
  for k,vals in post_r['by_kind'].items():
   for d,n in vals.items():counts[d]+=n;kind[k][d]+=n
  full=Counter(locs0);a=resources(pre,79,'best');b=resources(post,79,'best')
  for r in (a,b):
   for k in ('idle','two','single','prep','readout'):full[k]+=r.get(k,0)
  for k,n in (('single',15),('idle',64)):
   full[k]+=n;counts['reject_post_syndrome']+=3*n;kind[k]['reject_post_syndrome']+=3*n
  full['readout']+=15;counts['accepted_contained']+=15;kind['readout']['accepted_contained']+=15
  full['idle']+=64;counts['accepted_contained']+=3*64;kind['idle']['accepted_contained']+=3*64
  full['single']+=w;full['idle']+=64-w;counts['accepted_contained']+=3*64;kind['single']['accepted_contained']+=3*w;kind['idle']['accepted_contained']+=3*(64-w)
  n=sum(full.values());branches=sum((15 if k=='two' else 1 if k=='readout' else 3)*v for k,v in full.items());assert sum(counts.values())==branches
  reject=sum(kind_weight(k)*v for k,vals in kind.items() for d,v in vals.items() if d.startswith('reject'))/15
  row={'support_weight':w,'actual_logical_mask':tt['logical_mask'],'actual_physical_mask':m,'all_locations':n,'all_single_branches':branches,'outcomes':dict(counts),'by_kind':{k:dict(v) for k,v in kind.items()},'one_event_reject_coefficient':reject,'accepted_uncontained':0,'ticks':len(L)+a['ticks']+b['ticks']+3,'peak_total_wires':79+max(a['peak_cat_ancillas'],b['peak_cat_ancillas']),'control_gates':sum(len(l) for l in L if l and l[0][0]=='CX')+a['control_gates']+b['control_gates'],'locations':dict(full),'post_checks':post,'pre_resources':a,'post_resources':b,'conditional_two_plus_bounds':{}}
  for p in (1e-12,1e-11,1e-10,1e-9,1e-8,1e-7):
   N=2*n;tail=math.comb(N,2)*p*p;clean=(1-p)**N
   row['conditional_two_plus_bounds'][str(p)]={'accepted_wrong_unconditional_upper':min(1,tail),'accepted_wrong_given_acceptance_upper':min(1,tail/clean),'acceptance_lower':clean,'exposed_P8_single_Z_probability':p/3}
  print(w,n,branches,counts,'ticks',row['ticks'],'CX/CZ',row['control_gates'],flush=True)
  report['arms'].append(row)
 report['locally_certified_gadgets']=[]
 for w,axis in sorted({(m.bit_count(),a) for row in report['arms'] for a,m,t in pre+row['post_checks']}):
  _,R=local(w,axis,'best');report['locally_certified_gadgets'].append({'w':w,'axis':axis,**R})
 (HERE/'compact-receipt.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':compact_census()
