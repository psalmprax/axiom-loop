"""Frozen fresh adversarial circuits before inspecting R4 implementation."""
import random
from dense_process import circuit,equivalent
def panels(seed=20261231163017):
 rng=random.Random(seed)
 positive=[];negative=[]
 for n in (3,4,5):
  for i in range(8):
   a,b,c=rng.sample(range(n),3)
   prefix=[['H',a],['CX',a,b],['S',c],['T',b]]
   suffix=[['H',c],['CZ',a,b]]
   gate=['CCX',a,b,c]
   # Reversed CCX controls commute exactly, even after entangling prefix.
   positive.append((circuit(n,prefix+[gate,['CCX',b,a,c]]+suffix),circuit(n,prefix+suffix),'ccx_reversed_control'))
   badcases=[
    (prefix+[gate,['Z',c],gate]+suffix,prefix+[['Z',c]]+suffix,'phase_debt'),
    (prefix+[gate,['H',c],gate]+suffix,prefix+[['H',c]]+suffix,'hadamard_barrier'),
    (prefix+[['CX',a,b],['CX',b,c],['CX',a,b]]+suffix,prefix+[['CX',b,c]]+suffix,'overlap'),
    (prefix+[['T',a],['TDG',a]]+suffix,prefix+[['T',a]]+suffix,'single_phase_drop'),
   ]
   for g,h,label in badcases:negative.append((circuit(n,g),circuit(n,h),label))
  # Metadata and global phase distinction.
  negative.append((circuit(n,[['X',0],['Z',0],['X',0],['Z',0]]),circuit(n,[]),'global_phase'))
  negative.append((circuit(n,[['H',0]],[0,1]),circuit(n,[['H',0]],[1,0]),'reordered_measure'))
 return positive,negative
if __name__=='__main__':
 p,n=panels();summary={'positives':0,'negatives':0,'phase_only_global':0,'amplitudes':0,'choi_entries':0,'mixed_entries':0}
 for a,b,label in p+n:
    r=equivalent(a,b);ok=(a,b,label)in p
    assert r['equal']==ok,(label,r)
    if label=='global_phase':assert r['entangled_choi_max']<1e-12 and r['unitary_max']>1;summary['phase_only_global']+=1
    summary['positives'if ok else'negatives']+=1
    summary['amplitudes']+=r.get('amplitudes',0);summary['choi_entries']+=r.get('choi_matrix_entries',0);summary['mixed_entries']+=r.get('mixed_matrix_entries',0)
 print(summary)
