"""Independent literal KMB readback; exact Boolean bitplane replay and phase proof."""
import io,sys,json,hashlib
from pathlib import Path
import numpy as np
import kickmix as km

def mul(a,b,poly):
 c=0
 for j in range(b.bit_length()):
  if b>>j&1:c^=a<<j
 while c.bit_length()>=poly.bit_length():c^=poly<<(c.bit_length()-poly.bit_length())
 return c

def power(a,n,poly):
 # independently use linear repeated multiply rather than exponentiation by squaring
 r=1
 for _ in range(n):r=mul(r,a,poly)
 return r

def pack(x,n):
 return [int.from_bytes(np.packbits((x>>j&1).astype(np.uint8),bitorder='little').tobytes(),'little')for j in range(n)]
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def replay(ops,state):
 t=list(state)
 for op,regs in ops:
  if op=='CX':c,o=regs;t[o]^=t[c]
  elif op=='CCX':a,b,o=regs;t[o]^=t[a]&t[b]
  elif op=='SWAP':a,b=regs;t[a],t[b]=t[b],t[a]
  else:raise ValueError('unexpected non-permutation op '+op)
 return t

def main(root):
 p=json.loads((root/'projected-norm-receipt.json').read_text());rr=p['native_tower']['to_tower'];sources=np.arange(4096,dtype=np.uint16)
 # independently compute x^65 as 65 raw polynomial multiplications and read subfield coordinate.
 norms=[]
 for x in range(4096):
  z=power(x,65,4179);n=sum(((v&z).bit_count()%2)<<j for j,v in enumerate(rr));assert n<64;norms.append(n)
 receipt=[];all_lanes=0;bad=0
 for r in p['rows']:
  k=r['k'];lam=r['lam'];cert=r['certificate'];emb=cert['subfield_embedding']
  def proj(n):
   x=mul(lam,n,67);q=1<<k;y=0
   for j in range(6//k):y^=power(x,q**j,67)
   return emb.index(y)
  values=np.array([proj(n)for n in norms],dtype=np.uint16)
  N=4096*(1<<k);xs=np.tile(sources,1<<k);ds=np.repeat(np.arange(1<<k,dtype=np.uint16),4096)
  inp=pack(xs,12)+pack(ds,k);expected=pack(xs,12)+pack(ds^np.tile(values,1<<k),k)
  row={'k':k,'lambda':lam,'lanes':N}
  for key in ('baseline','candidate'):
   path=root/(f'gf{1<<k}-lambda{lam:02}-{key}.kmb')
   assert digest(path)==r[key]['sha256'];c=km.Circuit.from_file(path,format='kmb');s=io.StringIO();c.to_file(s,format='kmx')
   ops=[]
   for line in s.getvalue().splitlines():
    op,*args=line.split();reg=tuple(int(a[1:])for a in args);assert len(reg)==(3 if op=='CCX' else 2)and len(set(reg))==len(reg)and max(reg)<12+k
    ops.append((op,reg))
   assert len(ops)==r[key]['operations'] and sum(op=='CCX'for op,_ in ops)==r[key]['T']
   assert replay(ops,inp)==expected
   # Phase proof: only ordinary positive permutation matrices, no relative phase or measurement branches.
   row[key+'_phase_proven']=True
   if key=='candidate':
    j=next(i for i,(op,_)in enumerate(ops)if op=='CCX');badstate=replay(ops[:j]+ops[j+1:],inp)
    changed=0
    for a,b in zip(badstate,expected):changed|=a^b
    row['omitted_CCX_detected_lanes']=changed.bit_count();assert changed
    bad+=1
   all_lanes+=N
  receipt.append(row)
 result={'passed':True,'exact_independent_bitplane_lanes':all_lanes,'KMB_binary_pairs':len(receipt),'omitted_CCX_controls_detected':bad,'all_operations_positive_permutations':True,'source_receipt_sha256':digest(root/'projected-norm-receipt.json'),'rows':receipt}
 (root/'independent-replay.json').write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items()if k!='rows'})
if __name__=='__main__':main(Path(sys.argv[1]))
