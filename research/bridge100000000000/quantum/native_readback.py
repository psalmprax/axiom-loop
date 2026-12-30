"""Fresh immutable decoder byte/ABI/operation/Boolean-window readback.
Official Kickmix competition kit not retained in restored archive; this does NOT run official shots.
"""
from pathlib import Path
import json,sys,hashlib,time
from collections import Counter
import numpy as np
P=Path(__file__).parent
D=P.parents[1]/'restore100b/validation'
sys.path.insert(0,str(D/'dependencies'))
from verify_tensor17 import K,sha,poly
def main():
 t=time.time();old={}
 for f in (D/'input').glob('unit-*.json'):
  for row in json.loads(f.read_text())['windows']:
   assert row['id'] not in old;old[row['id']]=row['ops']
 assert len(old)==413
 g=json.loads((D/'merged-plan.json').read_text())['wins'];b=json.loads((D/'bridge-plan.json').read_text())['wins']
 gm={x['id']:x for x in g};bm={x['id']:x for x in b};assert set(gm)==set(bm)==set(old)
 # Recover the physical wire bijection from all paired op literals, not trusted wrapper summary.
 M={};inverse={}
 for i in gm:
  for a,c in zip(gm[i]['ops'],bm[i]['ops']):
   assert a[0]==c[0] and len(a)==len(c)
   for x,y in zip(a[1:],c[1:]):
    assert M.get(x,y)==y and inverse.get(y,x)==x;M[x]=y;inverse[y]=x
 assert all(q in M for ops in old.values()for op in ops for q in op[1:])
 rows={};expected={'geo':('b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09',161250044,gm),'bridge':('817e7444ee34985cc4ff65a7813fa8b4b5c1353435be1a239d072a0ed9aede1d',161383324,bm)}
 for name,(h,n,plan) in expected.items():
  p=P/f'{name}.kmb';assert sha(p)==h
  k=K(p);assert k.nq==900 and len(k.op)==n
  # Count all opcodes across actual opcode stream and validate complete operand column counts.
  opcounts=np.zeros(256,np.int64)
  for a in range(0,n,1<<22):opcounts+=np.bincount(k.op[a:a+(1<<22)],minlength=256)
  # Native header counts record three-qubit operand slots; count actual three-arity opcodes 48 and 49.
  tlike=int(sum(opcounts[i]for i in range(256)if (i%64)//16==3));assert tlike==317207,(name,tlike)
  m=json.loads((D/f'native/{name}-splice.json').read_text())
  assert m['candidate_sha256']==h and len(m['windows'])==413
  bounds=[0,n];positions={}
  for w,x in zip(sorted(plan.values(),key=lambda z:z['start']),m['windows']):
   assert w['start']==x['old'][0] and w['end']==x['old'][1];a,z=x['new'];positions[w['id']]=(a,z);bounds.extend([a,z])
  ranks=k.rank(bounds);count=0;rows2=[]
  for i,w in plan.items():
   a,z=positions[i];actual=k.literal(a,z,ranks);assert actual==w['ops']
   orig=old[i]if name=='geo'else [[op[0],*(M[q]for q in op[1:])]for op in old[i]]
   wires=sorted({q for op in orig+actual for q in op[1:]})
   A,_,_=poly(orig,wires);B,_,_=poly(actual,wires);assert A==B
   count+=1;rows2.append({'id':i,'start':a,'end':z,'wires':len(wires),'exact_dirty_input_anf_equal':True})
  rows[name]={'sha256':h,'bytes':p.stat().st_size,'qubits':k.nq,'classical_bits':k.nb,'instructions':n,'static_t_like':tlike,'opcode_counts':{str(i):int(x)for i,x in enumerate(opcounts)if x},'windows':count,'window_rows':rows2}
  print(name,count,n,tlike,flush=True)
 out={'scope':'actual immutable raw decoder binaries exact byte identity, complete ABI and opcode scan, direct physical window ANF equivalence read back on both frozen candidates; not official-core sampler replay, no new decoder or score claim','rows':rows,'physical_mapping_wires':len(M),'total_exact_window_replays':sum(v['windows']for v in rows.values()),'prior_official_shots_per_decoder':4096,'fresh_official_shots':0,'official_kit_unavailable':'restored user artifacts omit licensed competition simulator and verifier; no substitution for pinned official verifier','seconds':time.time()-t}
 (P/'native-readback-receipt.json').write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items()if k!='rows'})
if __name__=='__main__':main()
