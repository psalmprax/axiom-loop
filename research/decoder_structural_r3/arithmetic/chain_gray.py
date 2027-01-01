"""All 32 serialized physical heads, matched native and independent per-head host oracle.
Synthetic bank input only; no complete decoder/prefix claim.
"""
from verify_gray import *
import time

def run_chain(width,lanes=128):
 rng=np.random.default_rng(202612319988+width);s=rng.integers(0,2,(width,lanes),dtype=np.uint8).astype(bool);s[878:]=False;s[876,:lanes//2]=True;s[876,lanes//2:]=False
 p0,p1,n,d=layout(31);nodes=[0]+[j for j in range(1,17)for _ in range(2)];Q=[2048^mul(2*j,2*j)^(2*j)for j in range(17)]
 for k in range(min(32,lanes//2)):
  old=[word(s,w,k)for w in d];rv=rem(old,Q[nodes[31]]);new=[(0,0),(1,0),(0,1),(3,7)][k%4]
  for z in range(2):put(s,d[z],old[z]^rv[z]^new[z],k)
 expected=s.copy();all_checks=[]
 for head in reversed(range(32)):
  m=mapping_for(head,width);p0,p1,n,d=layout(head);trans=lambda w:[m[q]for q in w];p0,p1=trans(p0),trans(p1);n,d=list(map(trans,n)),list(map(trans,d));c=Q[nodes[head]];counts={'unit':0,'unit_refusal':0,'selector_refusal':0}
  for k in range(lanes):
   if not expected[m[876],k]:counts['selector_refusal']+=1;continue
   dv=[word(expected,w,k)for w in d];rv=rem(dv,c)
   if not any(rv):counts['unit_refusal']+=1;continue
   nv=[word(expected,w,k)for w in n];p=[word(expected,p0,k),word(expected,p1,k)];Y=padd(pmul([c,1,1],nv),pmul(p,dv));assert len(Y)==len(n)+2
   for w,v in zip([p0,p1]+n,Y):put(expected,w,v,k)
   counts['unit']+=1
  all_checks.append((head,expected.copy(),counts))
 rows=[];q=km.array([km.q(i)for i in range(width)])
 for label,root in [('R1',HERE/'r1'/'binaries'/str(width)),('Core',HERE/'core-output'/str(width))]:
  forward=[km.Circuit.from_file(str(root/f'forward-{j:02}.kmb'),format='kmb')for j in range(32)]
  inverse=[km.Circuit.from_file(str(root/f'inverse-{j:02}.kmb'),format='kmb')for j in range(32)]
  for seed in (31611,31613):
   z=km.Simulator(batch_size=lanes,seed=seed,counting_operations=True);z.use_same_registers_as(forward[0]);z.write_across_shots(q,s);t=time.monotonic()
   for C,(head,goal,counts)in zip(forward,all_checks):
    z.do(C);a=z.read_across_shots(q);p=z.read_phase_flipped_across_shots();assert np.array_equal(a,goal)and not p.any(),(width,label,seed,head,int((a^goal).any(axis=0).sum()),int(p.sum()))
   ft=int(z.operation_statistics().num_toffoli_like);ftop=int(z.operation_statistics().num_instructions);forward_seconds=time.monotonic()-t
   for C in reversed(inverse):z.do(C)
   a=z.read_across_shots(q);p=z.read_phase_flipped_across_shots();assert np.array_equal(a,s)and not p.any(),(width,label,seed,'inverse')
   row={'width':width,'arm':label,'seed':seed,'lanes':lanes,'forward_heads':32,'inverse_heads':32,'forward_active_T':ft,'roundtrip_active_T':int(z.operation_statistics().num_toffoli_like),'forward_instruction_total':ftop,'roundtrip_instruction_total':int(z.operation_statistics().num_instructions),'forward_value_errors':0,'inverse_value_errors':0,'phase_errors':0,'scratch_errors':0,'forward_seconds':forward_seconds,'roundtrip_seconds':time.monotonic()-t};rows.append(row);print(row,flush=True)
 receipt={'scope':'synthetic arbitrary dirty host-packed bank all 32 forward/inverse physical heads; independent polynomial oracle checked each step; not complete decoder or official score','passed':True,'width':width,'rows':rows,'total_native_lanes':sum(r['lanes']for r in rows),'per_head_counts':[{'head':h,**c}for h,_,c in all_checks]};(HERE/f'core-chain-{width}.json').write_text(json.dumps(receipt,indent=2)+'\n')
if __name__=='__main__':run_chain(int(sys.argv[1]),int(sys.argv[2])if len(sys.argv)>2 else 128)
