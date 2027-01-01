"""Exact trace projection of authorized native GF4096 quadratic norm.
New ABI: |x>|dirty> -> |x>|dirty XOR Tr(lambda*N(x))>.
Not a replacement for full six-output norm. Source-preserving, no measurements.
"""
from pathlib import Path
import sys,hashlib,json
import numpy as np
import kickmix as km
import tower_inverse as native
from field_tensor import apply_linear,invert_binary_columns,symmetric_tensor

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def parity(x):return x.bit_count()&1
def mul(a,b,poly=67):
 size=1<<(poly.bit_length()-1);z=0
 while b:
  if b&1:z^=a
  b>>=1;a<<=1
  if a&size:a^=poly
 return z

def pw(x,n,poly=67):
 y=1
 while n:
  if n&1:y=mul(y,x,poly)
  x=mul(x,x,poly);n>>=1
 return y

def xor(xs):
 a=0
 for x in xs:a^=x
 return a

def invlin(cols):return invert_binary_columns(cols)
def rowmask(f,n):return sum(f(1<<j)<<j for j in range(n))

def get_field(k):
 poly=int(km.GF2Field(k).modulus)
 if k==1:return (poly,[0,1])
 beta=next(x for x in range(2,64)if xor(pw(x,j)for j in range(k+1)if poly>>j&1)==0)
 emb=[xor(pw(beta,j)for j in range(k)if u>>j&1)for u in range(1<<k)]
 assert len(set(emb))==len(emb)
 assert all(mul(emb[a],emb[b])==emb[mul(a,b,poly)]for a in range(len(emb))for b in range(len(emb)))
 return poly,emb

def project(k,lam):
 poly,emb=get_field(k);n=6//k;q=1<<k
 def project(x):return emb.index(xor(pw(mul(lam,x),q**i)for i in range(n)))
 # choose F_q basis {1,t,...,t^(n-1)} of K and induced binary map
 for t in range(2,64):
  E=[pw(t,j)for j in range(n)]
  cols=[mul(e,emb[1<<b])for e in E for b in range(k)]
  try:rows=invlin(cols);break
  except ValueError:continue
 else:raise AssertionError('no subfield basis')
 D=[next(d for d in range(1,64)if all(project(mul(e,d))==int(i==j)for j,e in enumerate(E)))for i in range(n)]
 colsD=[mul(d,emb[1<<b])for d in D for b in range(k)];rowD=invlin(colsD)
 small=km.GF2Field(k);terms=[]
 for i in range(n):
  for l,r,w in symmetric_tensor(k,small):
   a=xor(rows[i*k+j]for j in range(k)if l>>j&1)
   b=xor(rowD[i*k+j]for j in range(k)if r>>j&1)
   terms.append((a,b,w))
 assert all(xor(w for a,b,w in terms if parity(a&x)and parity(b&y))==project(mul(x,y))for x in range(64)for y in range(64))
 return project,terms,{'basis':E,'trace_dual_basis':D,'lambda':lam,'subfield_embedding':emb}

def tensor(k,lam,info):
 p,terms,meta=project(k,lam)
 baseline=[(a,b,p(w))for a,b,w in native.kernel(6)if p(w)]
 delta=info['delta'];rows=info['to_tower'];L=rows[:6];R=rows[6:]
 def lift(m,rows):return xor(r for i,r in enumerate(rows)if m>>i&1)
 # native source in polynomial basis; conjugate parities by exact tower map.
 def adapt(ts):return [(lift(a,L),lift(b,R),w)for a,b,w in ts]
 vals=[]
 for j in range(12):
  v=apply_linear(rows,1<<j);a,b=v&63,v>>6
  vals.append(p(mul(a,a)^mul(delta,mul(b,b))))
 # use disjoint left/right coordinate registers after basis map, not lifted full masks which can overlap
 return p,terms,baseline,meta,vals

def emit_linear(rows,qs):
 work=list(rows);ops=[]
 for col in range(len(rows)):
  pivot=next(i for i in range(col,len(rows))if work[i]>>col&1)
  if pivot!=col:
   work[col],work[pivot]=work[pivot],work[col];ops.append(f'SWAP q{qs[col]} q{qs[pivot]}')
  for i in range(len(rows)):
   if i!=col and work[i]>>col&1:
    work[i]^=work[col];ops.append(f'CX q{qs[col]} q{qs[i]}')
 assert work==[1<<i for i in range(len(rows))]
 return list(reversed(ops))
def build(terms,k,info,projection):
 begin=emit_linear(info['to_tower'],list(range(12)));ops=list(begin)
 def parity_gate(mask,regs):
  selected=[r for i,r in enumerate(regs)if mask>>i&1];assert selected
  return selected[0],[f'CX q{j} q{selected[0]}'for j in selected[1:]]
 for m,n,w in terms:
  a,x=parity_gate(m,range(6));b,y=parity_gate(n,range(6,12));c,z=parity_gate(w,range(12,12+k))
  # conjugate output fanout with reverse of parity_gate orientation
  zz=['CX '+s.split()[2]+' '+s.split()[1] for s in z]
  ops+=x+y+zz+[f'CCX q{a} q{b} q{c}']+zz[::-1]+y[::-1]+x[::-1]
 for j in range(6):
  for q,v in [(j,projection(mul(1<<j,1<<j))),(6+j,projection(mul(info['delta'],mul(1<<j,1<<j))))]:
   for b in range(k):
    if v>>b&1:ops.append(f'CX q{q} q{12+b}')
 ops+=begin[::-1]
 return ops

def native_test(ops,k,expected,filename):
 # Exact permutation gates preserve arbitrary superpositions; native basis readback checks every dirty source/target pair.
 c=km.Circuit('\n'.join(ops)+'\n');c.to_file(filename,format='kmb');c=km.Circuit.from_file(filename,format='kmb')
 q=km.array([km.q(i)for i in range(12+k)])
 N=4096*(1<<k);xs=np.tile(np.arange(4096,dtype=np.uint16),1<<k);ds=np.repeat(np.arange(1<<k,dtype=np.uint16),4096)
 bits=lambda a,n:((a[None,:]>>np.arange(n,dtype=np.uint16)[:,None])&1).astype(bool)
 before=np.vstack((bits(xs,12),bits(ds,k)));after=np.vstack((bits(xs,12),bits(ds^np.tile(expected,1<<k),k)))
 sim=km.Simulator(batch_size=N,seed=94123,counting_operations=True);sim.use_same_registers_as(c);sim.write_across_shots(q,before);sim.do(c)
 errors=int((sim.read_across_shots(q)^after).any(axis=0).sum());phase=int(sim.read_phase_flipped_across_shots().sum())
 assert not(errors or phase)
 return dict(width=c.num_qubits,T=int(c.operation_statistics().num_toffoli_like),operations=len(c),lanes=N,errors=errors,phase_errors=phase,sha256=sha(filename))

def main(out):
 out.mkdir(exist_ok=True,parents=True)
 assert sha(km.__file__)=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
 info=native.quadratic_basis(12)
 # All polynomial/tower labels independently checked against original Kickmix arithmetic and relative Frobenius.
 F=km.GF2Field(12)
 for x in range(4096):
  a=apply_linear(info['to_tower'],x)&63;b=apply_linear(info['to_tower'],x)>>6
  norm=mul(a,a)^mul(a,b)^mul(info['delta'],mul(b,b))
  z=pw(x,65,4179)
  assert F.pow(x,65)==z and apply_linear(info['to_tower'],z)==norm
 rows=[];counter=0;bad=0;lane_count=0
 for k in (1,2,3):
  for lam in range(1,64):
   p,terms,baseline,meta,_=tensor(k,lam,info)
   expected=np.array([p(apply_linear(info['to_tower'],pw(x,65,4179)))for x in range(4096)],dtype=np.uint16)
   # Some projected native baseline terms naturally vanish; compare the stronger direct projected baseline, not only full 15T.
   # All 63 masks for k=1 and subgroup-orbit reps for k=2,3 get both native binary replays.
   _,emb=get_field(k)
   if lam!=min(mul(lam,e)for e in emb[1:]):continue
   tag=f'gf{1<<k}-lambda{lam:02}'
   a=native_test(build(baseline,k,info,p),k,expected,out/(tag+'-baseline.kmb'))
   b=native_test(build(terms,k,info,p),k,expected,out/(tag+'-candidate.kmb'))
   assert a['T']==len(baseline) and b['T']==len(terms)
   rows.append(dict(k=k,lam=lam,orbit_size=len(emb)-1,baseline=a,candidate=b,saved=a['T']-b['T'],**{'certificate':meta}))
   lane_count+=a['lanes']+b['lanes'];counter+=1
   print(tag,a['T'],b['T'],flush=True)
 # Negative control: incorrect relative trace coefficient.
 p1,_,_,_,_=tensor(1,1,info);p2,_,_,_,_=tensor(1,2,info)
 bad=sum(p1(apply_linear(info['to_tower'],pw(x,65,4179)))!=p2(apply_linear(info['to_tower'],pw(x,65,4179)))for x in range(4096));assert bad
 result={'scope':'native source-preserving dirty trace-projected norm component only; no confirmed complete decoder occurrence or score',
 'native_sha256':sha(km.__file__),'pinned_source':{str(Path(native.__file__).name):sha(native.__file__)},'native_tower':info,'field_input_checks':4096,
 'trace_maps_analytic_checked':189,'representative_binary_pairs':counter,'native_signed_lanes':lane_count,'wrong_lambda_detected_inputs':bad,'rows':rows}
 (out/'projected-norm-receipt.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
