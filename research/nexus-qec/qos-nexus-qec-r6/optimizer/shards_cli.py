"""Operational rank/shard routing and actual deterministic fault-replay samples."""
import argparse,hashlib,json,sys
from pathlib import Path
from partition import Domain,A,SHARDS,D,R
def sha(x):return hashlib.sha256(x).hexdigest()
def load():
 for p in (R/'qos-nexus-qec-r3/circuit/deps',R/'qos-nexus-qec-r2/circuit'):sys.path.insert(0,str(p))
 from projected_bound import full_circuit
 c,_=full_circuit('x',31);p=json.loads((D/'partition-receipt.json').read_text());assert sha(str(c).encode())==p['circuit_sha256']
 catalog={a:[]for a in A}
 for idx,ins in enumerate(c):
  op=ins.name;t=ins.targets_copy()
  if op in ('X_ERROR','Z_ERROR','Y_ERROR'):a=1;w=1
  elif op=='DEPOLARIZE1':a=3;w=1
  elif op=='DEPOLARIZE2':a=15;w=2
  else:continue
  for j in range(0,len(t),w):catalog[a].append([idx,[x.value for x in t[j:j+w]]])
 assert sha(json.dumps(catalog,sort_keys=True,separators=(',',':')).encode())==p['actual_location_catalog_sha256']
 return c,catalog,Domain({a:len(v)for a,v in catalog.items()})
def injected(c,catalog,pattern):
 import stim
 chosen={}
 for a,i,j in pattern:
  idx,qs=catalog[a][i];op=c[idx].name if False else None # Stim indexing is actual flattened instruction index
  chosen.setdefault(idx,[]).append((a,qs,j))
 out=stim.Circuit()
 for idx,ins in enumerate(c):
  op=ins.name
  if op not in ('X_ERROR','Y_ERROR','Z_ERROR','DEPOLARIZE1','DEPOLARIZE2'):out.append(ins);continue
  for a,qs,j in chosen.get(idx,[]):
   if a==1:out.append(op,qs,1.0);continue
   labels=('I','X','Z','Y')
   if a==3:out.append(labels[j+1]+'_ERROR',qs,1.0)
   else:
    u,v=divmod(j+1,4)
    for q,l in zip(qs,(u,v)):
     if l:out.append(labels[l]+'_ERROR',[q],1.0)
 return out
def actual(c,cat,pattern):
 import numpy as np
 from projected_decoder import matching,pack_project
 f=injected(c,cat,pattern);ds,obs=f.compile_detector_sampler(seed=991).sample(1,separate_observables=True,bit_packed=True)
 return ds,obs
def replay(c,cat,dm):
 import numpy as np
 from projected_decoder import matching,pack_project
 g=json.loads((R/'qos-nexus-qec-r2/circuit/graph-x31.json').read_text());m=matching(g);rows=[]
 shards=(0,1,1234567,SHARDS//2,SHARDS-2,SHARDS-1)
 for s in shards:
  lo,hi=dm.interval(s)
  for rank in (lo,hi-1):
   pat=dm.unrank(rank);d,o=actual(c,cat,pat);dd=np.zeros_like(d);oo=np.zeros_like(o)
   for v in pat:
    a,b=actual(c,cat,[v]);dd^=a;oo^=b
   assert np.array_equal(dd,d)and np.array_equal(oo,o)
   z=pack_project(d,g['selected_detector_ids']);p=m.decode_batch(z,bit_packed_shots=True,bit_packed_predictions=True)
   rows.append({'shard':s,'rank':str(rank),'faults':[list(v)for v in pat],'syndrome_sha256':sha(d.tobytes()),'actual_observable':int(o[0,0]),'predicted_observable':int(p[0,0]),'logical_failure':bool(int(o[0,0])!=int(p[0,0])),'single_signature_xor_match':True})
 out={'passed':True,'actual_full_pattern_replays':len(rows),'actual_single_pattern_replays':sum(len(v['faults'])for v in rows),'rows':rows,'scope':'selected first/last rank of six owned virtual shards, actual pinned d31 instructions and deterministic injected physical errors, original projected matching; 10T analytical partition not enumerated.'}
 (D/'shard-replay.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':')));return out
def main():
 p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--rank',help='JSON list of [category,location,alternative]');g.add_argument('--unrank',type=int);g.add_argument('--shard',type=int);g.add_argument('--replay',action='store_true');a=p.parse_args()
 c,cat,dm=load()
 if a.rank is not None:
  r=dm.rank([tuple(x)for x in json.loads(a.rank)]);v={'rank':str(r),'owner_shard':dm.shard(r)}
 elif a.unrank is not None:
  pat=dm.unrank(a.unrank);v={'faults':pat,'physical_locations':[cat[k][i]for k,i,j in pat],'owner_shard':dm.shard(a.unrank)}
 elif a.shard is not None:
  lo,hi=dm.interval(a.shard);v={'shard':a.shard,'rank_interval':[str(lo),str(hi)],'count':hi-lo}
 else:v=replay(c,cat,dm)
 print(json.dumps(v,indent=2))
if __name__=='__main__':main()
