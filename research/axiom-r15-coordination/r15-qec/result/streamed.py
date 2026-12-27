"""One-sided CSS phase-domain detection and streamed reusable encoded resources.
Single total fault, clean input, exact logical diagonal layer + weight≤1 residual
conditional on acceptance. Resource-Z faults corrected by destructive X decoder;
data-Z faults commute through entire diagonal layer. Detect X components only.
"""
from compact_injection import *
from collections import Counter,defaultdict
@lru_cache(None)
def axis_cover():
 sx,sz,_=frozen_data();rx,rz,lx,lz=code()
 dc=cover(sz,64,87292);ac=cover(rz,15,87293)
 assert reduce(operator.or_,dc)==(1<<64)-1 and reduce(operator.or_,ac)==(1<<15)-1
 return dc,ac
def chosen_local(w,axis,N):
 A=local(w,axis,False);B=local(w,axis,True)
 return min((A,B),key=lambda q:(sum(q[1]['locations'].values())+(N-w)*q[1]['ticks'],q[1]['peak_ancillas']))
def events(check,N):
 a,m,t=check;ss=list(bits(m));H,R=chosen_local(len(ss),a,N)
 for (x,z,flag,s,k),n in H.items():yield global_pauli(x,ss),global_pauli(z,ss),flag,s,k,n
 for q in set(range(N))-set(ss):
  for p in (1,2,3):yield (1<<q if p&1 else 0),(1<<q if p&2 else 0),0,0,'idle',R['ticks']
def loc_resources(checks,N):
 out=Counter();peak=0;ticks=0;cx=0
 for a,m,t in checks:
  w=m.bit_count();H,R=chosen_local(w,a,N)
  out.update(R['locations']);out['idle']+=(N-w)*R['ticks'];ticks+=R['ticks'];cx+=R['control_gates'];peak=max(peak,R['peak_ancillas'])
 return out,ticks,cx,peak
@lru_cache(None)
def resource_prepare(k):
 """Parallel independent resource encoders, pre-verification gadgets and phases.
All k blocks identical verified schedule; no cross-block preparation coupling.
Data idles occur only once per layer. Count all physical sites."""
 pre,state,reps,L,h,locs,bad=resource_checks();rx,rz,lx,lz=code()
 # Single block reference encoding h includes 64 shared data idles.
 counts=Counter();kind=defaultdict(Counter)
 for (x,z,q),n in h.items():
  if (x|z)&((1<<64)-1):
   assert not (x|z)>>64
   # Only data X/Y needs final data Z detection.
   cls='reject_final_data_X' if x else 'accepted_contained_data_Z'
   counts[cls]+=n;kind[q][cls]+=n
  else:
   if comm_report(x,z,pre):cls='reject_pre_syndrome'
   else:
    lab=comm_report(x,z,state);assert lab in reps
    u,v=reps[lab]
    cls='reject_resource_X' if u else 'accepted_exact_resource_Z' if v else 'accepted_exact'
   counts[cls]+=k*n;kind[q][cls]+=k*n
 R=Counter({q:k*n for q,n in locs.items()});R['idle']-=64*len(L)*(k-1);ticks=len(L);peak=64+15*k;cx=k*sum(len(l) for l in L if l and l[0][0]=='CX')
 # Every parallel check is disjoint, same duration, shared data idle.
 # Accepted fault in a resource check has local weight≤1 modulo checked
 # stabilizer. Later prechecks may reject, but if not, X/Y detected in
 # resource Z cover after joint, Z corrected by destructive X readout.
 for i,(axis,m,t) in enumerate(pre):
  w=m.bit_count();H,Rg=chosen_local(w,axis,15)
  ss=list(bits(m));future=pre[i+1:]
  for (x,z,flag,s,q),n in H.items():
   x=global_pauli(x,ss);z=global_pauli(z,ss)
   if flag:cls='reject_flag'
   elif s or comm_report(x,z,future):cls='reject_pre_syndrome'
   elif x:cls='reject_resource_X'
   elif z:cls='accepted_exact_resource_Z'
   else:cls='accepted_exact'
   counts[cls]+=k*n;kind[q][cls]+=k*n
  # Resource wires outside this check's support are idle. They can drive
  # later prechecks, and otherwise follow the same asymmetric rule.
  for q in set(range(64,79))-set(ss):
   for p in (1,2,3):
    x=1<<q if p&1 else 0;z=1<<q if p&2 else 0
    cls='reject_pre_syndrome' if comm_report(x,z,future) else 'reject_resource_X' if x else 'accepted_exact_resource_Z'
    counts[cls]+=k*Rg['ticks'];kind['idle'][cls]+=k*Rg['ticks']
  for cls,n in [('reject_final_data_X',128),('accepted_contained_data_Z',64)]:
   counts[cls]+=n*Rg['ticks'];kind['idle'][cls]+=n*Rg['ticks']
  for q,n in Rg['locations'].items():R[q]+=k*n
  R['idle']+=Rg['ticks']*(64+k*(15-w))
  ticks+=Rg['ticks'];peak=max(peak,64+15*k+k*Rg['peak_ancillas']);cx+=k*Rg['control_gates']
 # Transversal P8 on all resource wires in one tick; data idles.
 R['single']+=15*k;R['idle']+=64;ticks+=1
 for cls,n in [('reject_resource_X',30*k),('accepted_exact_resource_Z',15*k)]:
  counts[cls]+=n;kind['single'][cls]+=n
 for cls,n in [('reject_final_data_X',128),('accepted_contained_data_Z',64)]:counts[cls]+=n;kind['idle'][cls]+=n
 return counts,kind,R,ticks,cx,peak
@lru_cache(None)
def injection_phase(m,passive):
 """One active 15-wire resource plus passive prepared resources; sequential
two joint checks, then two resource-Z coverage checks, destructive X readout.
Data-X faults deferred to one final data Z cover after the whole layer."""
 dc,ac=axis_cover();rx,rz,lx,lz=code();N=79+15*passive
 J=('Z',m|(lz<<64),'J');checks=[J,J]+[('Z',v<<64,'S') for v in ac]
 cols=[comm_report(1<<q,0,checks) for q in range(N)] # Z-only checks
 def syn(x):return reduce(operator.xor,(cols[q] for q in bits(x)),0)
 counts=Counter();kind=defaultdict(Counter)
 for i,C in enumerate(checks):
  sfx=((1<<len(checks))-1)^((1<<(i+1))-1)
  for x,z,flag,s,q,n in events(C,N):
   reports=(syn(x)&sfx)|(s<<i);Jbits=reports&3
   if flag:cls='reject_flag'
   elif reports>>2:cls='reject_resource_syndrome'
   elif Jbits not in (0,3):cls='reject_joint_disagreement'
   elif x&((1<<64)-1):cls='reject_final_data_X'
   elif x>>79:cls='reject_passive_resource_X'
   elif Jbits:cls='accepted_wrong_joint'
   elif (x|z).bit_count()>1:cls='accepted_spread'
   elif z&((1<<64)-1):cls='accepted_contained_data_Z'
   elif (x|z)>>64:cls='accepted_exact_resource_readout'
   else:cls='accepted_exact'
   assert cls not in ('accepted_wrong_joint','accepted_spread'),(m,passive,i,C,x,z,flag,s,q,n,reports)
   counts[cls]+=n;kind[q][cls]+=n
 R,ticks,cx,anc=loc_resources(checks,N);peak=N+anc
 # Terminal X measurement of active resource. Each single reported bit
 # flip corrected; data idle Z persists, X/Y deferred. Passive resource
 # idles counted and dealt with at their own later injection/cover.
 R['readout']+=15;R['idle']+=64+15*passive;ticks+=1
 for q,cls,n in [('readout','accepted_exact_resource_readout',15),('idle','reject_final_data_X',128),('idle','accepted_contained_data_Z',64),('idle','reject_passive_resource_X',30*passive),('idle','accepted_exact_resource_Z',15*passive)]:
  counts[cls]+=n;kind[q][cls]+=n
 return counts,kind,R,ticks,cx,peak
@lru_cache(None)
def final_data():
 dc,ac=axis_cover();checks=[('Z',v,'S') for v in dc];N=64
 cols=[comm_report(1<<q,0,checks) for q in range(N)]
 def syn(x):return reduce(operator.xor,(cols[q] for q in bits(x)),0)
 counts=Counter();kind=defaultdict(Counter)
 for i,C in enumerate(checks):
  sfx=((1<<len(checks))-1)^((1<<(i+1))-1)
  for x,z,flag,s,q,n in events(C,N):
   reports=(syn(x)&sfx)|(s<<i)
   if flag:cls='reject_flag'
   elif reports:cls='reject_final_data_syndrome'
   else:cls='accepted_contained_final'
   assert flag or (x|z).bit_count()<=1
   counts[cls]+=n;kind[q][cls]+=n
 R,t,cx,anc=loc_resources(checks,N)
 # All logical Z feedback frame applied as at most one transversal
 # physical 64-wire layer, including idle locations. Uniform model
 # counts same 3 branches at active gate or idle; worst count all gates.
 R['single']+=64;counts['accepted_contained_final']+=192;kind['single']['accepted_contained_final']+=192;t+=1
 return counts,kind,R,t,cx,N+anc
def batch_stream(terms,k,with_final=True):
 counts=Counter();kind=defaultdict(Counter);R=Counter();ticks=cx=peak=0
 def add(item):
  nonlocal ticks,cx,peak
  c,kk,r,t,g,p=item;counts.update(c);R.update(r);ticks+=t;cx+=g;peak=max(peak,p)
  for q,v in kk.items():kind[q].update(v)
 for start in range(0,len(terms),k):
  block=terms[start:start+k];add(resource_prepare(len(block)))
  for i,t in enumerate(block):add(injection_phase(t['mask'],len(block)-i-1))
 if with_final:add(final_data())
 n=sum(R.values());branches=sum((15 if q=='two' else 1 if q=='readout' else 3)*v for q,v in R.items())
 assert sum(counts.values())==branches,(n,branches,sum(counts.values()),R)
 assert not any(d in ('accepted_wrong_joint','accepted_spread') for d in counts)
 reject=sum(kind_weight(q)*v for q,vals in kind.items() for d,v in vals.items() if d.startswith('reject'))/15
 return {'locations':n,'branches':branches,'ticks':ticks,'CX_CZ':cx,'peak_wires':peak,'location_types':dict(R),'outcomes':dict(counts),'reject_coefficient':reject,'accepted_uncontained':0}
def run():
 _,_,terms=frozen_data();base=json.loads((HERE/'compact-receipt.json').read_text());cost={r['support_weight']:r['all_locations'] for r in base['arms']}
 # All 78 desired phases; worst corrective stage for odd negative branches
 # is 52 additional even phases, all same logical masks. Physical Z frame
 # deferred through both stages; one final data cover, never hidden syndrome.
 correction=[dict(t,exponent=(2*t['exponent'])%8) for t in terms if t['exponent']%2]
 assert len(correction)==52 and len(terms)==78
 report={'scope':__doc__,'data_Z_cover':axis_cover()[0],'resource_Z_cover':axis_cover()[1],'arms':[],'actual_full_layer_first_phases':len(terms),'worst_negative_odd_corrections':len(correction),'reference_worst_locations':sum(cost[t['weight']] for t in terms+correction)}
 for k in (1,2,4,8):
  a=batch_stream(terms,k,False);b=batch_stream(correction,k,False);d=final_data()
  c,kk,r,t,g,p=d
  N=a['locations']+b['locations']+sum(r.values());branches=a['branches']+b['branches']+sum(c.values())
  merged=Counter(a['outcomes']);merged.update(b['outcomes']);merged.update(c)
  assert sum(merged.values())==branches
  v={'batch_size':k,'first_stage':a,'max_correction_stage':b,'final_data_cover_locations':sum(r.values()),'worst_locations':N,'worst_branches':branches,'worst_ticks':a['ticks']+b['ticks']+t,'worst_CX_CZ':a['CX_CZ']+b['CX_CZ']+g,'peak_wires':max(a['peak_wires'],b['peak_wires'],p),'outcomes':dict(merged),'accepted_uncontained':0}
  v['location_reduction_vs_R14']=1-N/report['reference_worst_locations'];v['conditional_bounds']={}
  for p in (1e-12,1e-11,1e-10,1e-9,1e-8):
   clean=(1-p)**N;v['conditional_bounds'][str(p)]={'acceptance_lower':clean,'bad_given_acceptance_upper':min(1,math.comb(N,2)*p*p/clean)}
  report['arms'].append(v);print(k,N,branches,v['worst_ticks'],v['worst_CX_CZ'],v['peak_wires'],v['location_reduction_vs_R14'],flush=True)
 (HERE/'streamed-receipt.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':run()
