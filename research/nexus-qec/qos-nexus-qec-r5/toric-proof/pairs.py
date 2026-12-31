"""Exact two-categorical-location failure coefficient plus all remaining fault-count tail."""
from bound import P,R,joint,projection,edges_from,F,DEN
import numpy as np,pymatching,collections,itertools,json,math,sys
sys.set_int_max_str_digits(0)
def run():
 results=[]
 for b in 'xz':
  c,_=joint.schedule.noisy(joint.optimize(joint.toric.circuit(4,b,0,4).without_noise()));q,ids,info,rows=projection.project_locations(c);es=edges_from(q,rows);keys=sorted(q);i={k:j for j,k in enumerate(keys)};n=len(ids);mat=pymatching.Matching();s=np.zeros((len(es),n),np.uint8);o=np.zeros((len(es),2),np.uint8)
  for j,(u,v,t,num,w,_)in enumerate(es):mat.add_edge(u,v,fault_ids={k for k in range(2)if t>>k&1},weight=w);s[j,u]=s[j,v]=1;o[j]=[t&1,t>>1]
  assert not np.any(mat.decode_batch(s)!=o)
  overlap=collections.Counter()
  for r in rows:
   for (k,v),(l,w)in itertools.combinations(sorted(r.items()),2):overlap[i[k],i[l]]+=v*w
  pairs=np.array(list(itertools.combinations(range(len(es)),2)),np.int64);a,b0=pairs.T
  ds=s[a]^s[b0];obs=o[a]^o[b0];pred=mat.decode_batch(ds);rng=np.random.default_rng(108);order=rng.permutation(len(ds));shadow=np.empty_like(pred)
  for start in range(0,len(order),257):
   perm=order[start:start+257];shadow[perm]=mat.decode_batch(ds[perm])
  assert np.array_equal(pred,shadow)
  bad=np.any(pred!=obs,axis=1)
  coeff=0;bad_pairs=0
  for (j,k),f in zip(pairs,bad):
   if f:
    w=es[j][3]*es[k][3]-overlap[int(j),int(k)];assert w>=0;coeff+=w;bad_pairs+=1
  # Pair entries with same graph edge XOR to identity; one zero projection plus edge corrected.
  # Coefficient counts all distinct physical location assignments in either edge orientation once.
  count=sum(info['categorical_location_counts'].values());no=F(999,1000);p=F(1,1000);two_fail=F(coeff,DEN**2)*no**(count-2);tail=1-sum(F(math.comb(count,k))*p**k*no**(count-k)for k in range(3));total=two_fail+tail
  results.append(dict(basis=b,actual_edge_pairs=len(pairs),actual_order_chunk_tie_replays=len(pairs),actual_failed_edge_pairs=bad_pairs,weighted_failure_coefficient_den_225_million=coeff,exact_two_fault_failure=str(two_fail),tail_at_least_three=str(tail),per_block_upper=str(total),display=float(total)))
  print(b,len(pairs),bad_pairs,coeff,float(total),flush=True)
 (P/'pairs.json').write_text(json.dumps(dict(passed=True,scope='Actual same integer-weight projected MWPM exhaustive distinct edge-pair signatures; same categorical-location cooccurrence subtracted exactly; zero/same-edge pairs corrected. Exact probability exactly two physical faults plus all >=3 tail. Not all higher faults.',rows=results),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run()
