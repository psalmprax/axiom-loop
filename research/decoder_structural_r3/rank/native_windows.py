from pathlib import Path
import hashlib,json,sys
import numpy as np
P=Path(__file__).parent
sys.path.insert(0,str(P.parent/'assets/contest/kickmix'))
import kickmix as km

def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
def literal(gs,ids,x):
 m={q:i for i,q in enumerate(ids)};a=x.copy()
 for op,*q in gs:
  q=[m[v]for v in q]
  if op==33:a[q[1]]^=a[q[0]]
  elif op==34:a[[q[0],q[1]]]=a[[q[1],q[0]]]
  elif op==49:a[q[2]]^=(a[q[0]]&a[q[1]])
  else:raise ValueError(op)
 return a

def native(gs,ids,x,ma,seed,path):
 b=km.CircuitBuilder();q=b.create_quantum_register(len(ids),'dirty');m=b.create_classical_register(len(ids),'mask');dm={i:q[j]for j,i in enumerate(ids)}
 for op,*args in gs:
  fn={33:b.cx,34:b.swap,49:b.ccx}[op];fn(*(dm[x]for x in args))
 for i in range(len(ids)):b.cz(q[i],m[i])
 cir=b.finish_circuit();cir.to_file(str(path));sim=km.Simulator(batch_size=x.shape[1],seed=seed,counting_operations=True);sim.use_same_registers_as(cir);sim.write_across_shots(q,x);sim.write_across_shots(m,ma);sim.do(cir)
 return sim.read_across_shots(q),sim.read_phase_flipped_across_shots(),dict(static_T=int(cir.operation_statistics().num_toffoli_like),active_T=int(sim.operation_statistics().num_toffoli_like),file_sha256=sha(path))

suffix=('-'+sys.argv[1])if len(sys.argv)>1 else '';r=json.loads((P/f'cost58-common-rank{suffix}-receipt.json').read_text());result=[];n=8192
for idx,row in enumerate(r['windows']):
 for inv in (False,True):
  old=row['old_gates'][::-1]if inv else row['old_gates'];new=row['candidate_gates'][::-1]if inv else row['candidate_gates'];ids=row['local_wires'];rng=np.random.default_rng(202612311505+idx*2+inv)
  x=rng.integers(0,2,(len(ids),n),dtype=np.uint8).astype(bool);ma=rng.integers(0,2,(len(ids),n),dtype=np.uint8).astype(bool)
  # Include complete selector-by-source panels on arbitrary dirty targets, plus random masks.
  j=ids.index(row['selector']);x[j,:4096]=False;x[j,4096:]=True
  for k,q in enumerate(row['source']):x[ids.index(q)]=((np.tile(np.arange(4096,dtype=np.uint16),2)>>k)&1).astype(bool)
  expect=literal(old,ids,x);phase=(expect&ma).sum(axis=0)%2;assert np.array_equal(expect,literal(new,ids,x))
  vals=[]
  for name,gs in [('old',old),('new',new)]:
   v,p,rec=native(gs,ids,x,ma,202612311515+idx*2+inv,P/f'window{suffix}-{idx}-{int(inv)}-{name}.kmb');rec.update(label=name,value_errors=int((v!=expect).any(axis=0).sum()),phase_errors=int((p!=phase).sum()));assert rec['value_errors']==rec['phase_errors']==0;vals.append(rec)
  assert vals[0]['static_T']==24 and vals[1]['static_T']==12
  result.append(dict(window=idx,inverse=inv,shots=n,results=vals))
out=dict(passed=True,native_sha256=sha(km.__file__),distinct_dirty_cases=n*len(result),actual_native_replays=n*len(result)*2,panels=result)
(P/f'local-native{suffix}-receipt.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n');print(out)
