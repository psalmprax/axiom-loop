"""Independent exact host polynomial head evaluation and original native replay."""
import json,sys,hashlib,itertools
from pathlib import Path
import numpy as np
import kickmix as km
HERE=Path(__file__).parent

def mul(a,b):
 c=0
 for j in range(b.bit_length()):
  if b>>j&1:c^=a<<j
 while c.bit_length()>12:c^=0x1053<<(c.bit_length()-13)
 return c

def pmul(a,b):
 v=[0]*(len(a)+len(b)-1)
 for i,x in enumerate(a):
  for j,y in enumerate(b):v[i+j]^=mul(x,y)
 return v

def padd(a,b):
 L=max(len(a),len(b));return [(a[i]if i<len(a)else 0)^(b[i]if i<len(b)else 0)for i in range(L)]
def rem(d,c):
 d=d[:]
 for j in reversed(range(2,len(d))):d[j-1]^=d[j];d[j-2]^=mul(c,d[j])
 return d[:2]
def word_at(i):return list(range(12*i,12*(i+1)))
def layout(i):
 N=34-i;D=35-i;p0=word_at(2*i);p1=word_at(2*i+1);n=[word_at(2*(i+1)+j)for j in range(N)];d=[word_at(2*(i+1)+N+j)for j in range(D)];return p0,p1,n,d

def mapping_for(i,width):
 m=list(range(width))
 for head in reversed(range(i+1,32)):
  p0,p1,n,d=layout(head);logical=list(range(24*head))+[q for w in d for q in w]+p0+p1+[q for w in n for q in w]+list(range(852,width));m=[m[q]for q in logical]
 return m

def run(c,s,seed):
 z=km.Simulator(batch_size=s.shape[1],seed=seed,counting_operations=True);z.use_same_registers_as(c);z.write_across_shots(km.array([km.q(i)for i in range(c.num_qubits)]),s);z.do(c);return z

def word(a,w,lane):return sum(int(a[q,lane])<<j for j,q in enumerate(w))
def put(a,w,val,lane):a[w,lane]=[(val>>i)&1 for i in range(12)]
def test_head(width,i,lanes=384):
 q=km.array([km.q(j)for j in range(width)]);rng=np.random.default_rng(20261231900+width+i);s=rng.integers(0,2,(width,lanes),dtype=np.uint8).astype(bool);s[878:]=False
 m=mapping_for(i,width);p0,p1,n,d=layout(i);transport=lambda w:[m[q]for q in w];p0,p1=transport(p0),transport(p1);n,d=list(map(transport,n)),list(map(transport,d));sel=m[876]
 nodes=[0]+[j for j in range(1,17)for _ in range(2)];j=nodes[i];c=2048^mul(2*j,2*j)^(2*j)
 for k in range(lanes):
  mode=k%8;dv=[word(s,w,k)for w in d];old=rem(dv,c)
  if mode<3 or 4<=mode<7:
   new=[(0,0),(1,0),(0,1)][mode%4]
   for z in range(2):put(s,d[z],dv[z]^old[z]^new[z],k)
  s[sel,k]=mode<4
 expect=s.copy();counts= {'selector_refusals':0,'unit_refusals':0,'scalar_units':0,'degree1_units':0}
 for k in range(lanes):
  dv=[word(s,w,k)for w in d];nv=[word(s,w,k)for w in n];p=[word(s,p0,k),word(s,p1,k)];rv=rem(dv,c)
  if not s[sel,k]:counts['selector_refusals']+=1
  elif not any(rv):counts['unit_refusals']+=1
  else:
   counts['scalar_units'if rv[1]==0 else 'degree1_units']+=1
   Y=padd(pmul([c,1,1],nv),pmul(p,dv));assert len(Y)==len(n)+2
   for w,v in zip([p0,p1]+n,Y):put(expect,w,v,k)
 j=31-i;name=f'forward-{j:02}.kmb';inv=f'inverse-{j:02}.kmb'
 rows=[]
 for label,root in [('R1',HERE/'r1'/'binaries'/str(width)),('Core',HERE/'core-output'/str(width))]:
  C=km.Circuit.from_file(str(root/name),format='kmb');CI=km.Circuit.from_file(str(root/inv),format='kmb')
  for seed in (131791,131793):
   z=run(C,s,seed);a=z.read_across_shots(q);p=z.read_phase_flipped_across_shots();err=int((a^expect).any(axis=0).sum());phase=int(p.sum());assert not(err or phase),(width,i,label,seed,err,phase)
   z.do(CI);a=z.read_across_shots(q);p=z.read_phase_flipped_across_shots();err2=int((a^s).any(axis=0).sum());phase2=int(p.sum());assert not(err2 or phase2)
   rows.append({'width':width,'head':i,'arm':label,'seed':seed,'lanes':lanes,'forward_value_errors':err,'forward_phase_errors':phase,'inverse_value_errors':err2,'inverse_phase_errors':phase2,**counts});print(rows[-1],flush=True)
 return rows

def micro():
 # 10 wires: ctrl,a,b,h,r,u,v,w,z? beta=uv^wz; output t1,t2.
 # exhaustive dirty h,r,target values and independent controls.
 ctrl,a,b,h,r,u,v,w,z,t1,t2=range(11)
 def C(q):return [f'CCX q{ctrl} q{q} q{h}']
 def R(t):return [f'CCX q{r} q{h} q{t}']
 def RF():return [f'CX q{t1} q{t2}',*R(t1),f'CX q{t1} q{t2}']
 beta=[f'CCX q{u} q{v} q{r}',f'CCX q{w} q{z} q{r}'];Cdiff=[f'CX q{a} q{b}',*C(b),f'CX q{a} q{b}']
 root1=R(t1)+C(a)+R(t1)+C(a);root2=R(t2)+C(b)+R(t2)+C(b)
 base=beta+root1+root2+beta[::-1]+root1+root2
 new=RF()+C(a)+R(t1)+Cdiff+R(t2)+beta+R(t2)+Cdiff+R(t1)+C(a)+RF()+beta[::-1]
 x=np.arange(1<<11,dtype=np.uint16);s=((x[None,:]>>np.arange(11,dtype=np.uint16)[:,None])&1).astype(bool);exp=s.copy();bv=(s[u]&s[v])^(s[w]&s[z]);exp[t1]^=s[ctrl]&s[a]&bv;exp[t2]^=s[ctrl]&s[b]&bv
 rows=[]
 for label,ops in [('R1-dirty',base),('Gray-dirty',new)]:
  C_=km.Circuit('\n'.join(ops));C_.to_file(str(HERE/(label+'.kmb')),format='kmb');C_=km.Circuit.from_file(str(HERE/(label+'.kmb')),format='kmb');z0=run(C_,s,20262);assert np.array_equal(z0.read_across_shots(km.array([km.q(j)for j in range(11)])),exp)and not z0.read_phase_flipped_across_shots().any();rows.append({'arm':label,'T':int(C_.operation_statistics().num_toffoli_like),'lanes':len(x),'phase_errors':0,'value_errors':0})
 print('micro',rows,flush=True);return rows
if __name__=='__main__':
 width=int(sys.argv[1]);heads=list(map(int,sys.argv[2:]))if len(sys.argv)>2 else [0,15,31];rows=[]
 for i in heads:rows+=test_head(width,i)
 receipt={'scope':'native paired head signed replays against independent polynomial oracle, not full decoder','passed':True,'rows':rows,'micro':micro(),'total_head_lanes':sum(r['lanes']for r in rows)}
 (HERE/f'core-native-check-{width}.json').write_text(json.dumps(receipt,indent=2)+'\n')
