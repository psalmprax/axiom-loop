"""Exact bounded terminal channel composition; no noisy outer operations admitted."""
from pathlib import Path
from fractions import Fraction as F
import hashlib,json,math,sys
D=Path(__file__).parent;R=D.parent.parent.parent
sys.path.insert(0,str(R/'qos-nexus-qec/rate-bound'))
import bch_codes as bch
bch.PRIMITIVE.update({4:0x13,8:0x11d,9:0x211,10:0x409,11:0x805})
N=10_000_000;S=10**100;TARGET=F(1,10**23);CAMPAIGN='f98df877d33d4c09769c70c07ba445105d7e71d52ca947d010db630be5d1b588'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ceil(q):return (q.numerator*S+q.denominator-1)//q.denominator
def tail(q,n,t):
 den=S**n;low=sum(math.comb(n,j)*q**j*(S-q)**(n-j)for j in range(t+1));return ((den-low)*S+den-1)//den
def categorical_tail(n,d,u,f):
 """Exact independent identical category upper: W=2 unflagged error,1 flag,0 neither."""
 assert isinstance(u,F) and isinstance(f,F) and 0<=u and 0<=f and u+f<=1 and 1<=d<=2*n+1
 a=[F(1)]+[F(0)]*d
 for i in range(n):
  b=[F(0)]*(d+1)
  for j,q in enumerate(a):
   b[j]+=q*(1-u-f);b[min(d,j+1)]+=q*f;b[min(d,j+2)]+=q*u
  a=b
 return a[-1]
def rat(x):return {'numerator':x.numerator,'denominator':x.denominator}
def main():
 src={};q={}
 for b in 'xz':
  p=R/f'qos-nexus-qec-r5/certificate/optimized-{b}13.json';a=json.load(open(p))
  gpath=R/f'qos-nexus-qec-r5/certificate/optimized-graph-{b}13.json';g=json.load(open(gpath))
  assert a['passed'] and a['distance']==13 and a['basis']==b and a['physical_qubits']==337 and sha(gpath)==a['new_graph_sha256'] and a['optimized_native_X_reset_readout'] and a['campaign_id']==CAMPAIGN and g['circuit_sha256']==a['r1_circuit_sha256']
  q[b]=F(a['per_memory_upper']);src[b]={'bound_sha256':sha(p),'graph_sha256':sha(gpath),'circuit_sha256':g['circuit_sha256'],'bound':rat(q[b]),'extraction_schedule_source_sha256':a['extraction_schedule_source_sha256'],'native_bound_source_sha256':a['native_source_sha256'],'noise_locations':a['physical_location_census']}
 s=json.load(open(D/'search.json'));rows=[];codes={};inner=capacity=0;bound={b:F(0) for b in q};remain=N
 for count,(n,k,_,seq) in s['best'][3]:
  assert n==math.prod(a for m,t,a,b in seq) and k==math.prod(b for m,t,a,b in seq)
  rr=[];cur={b:ceil(v)for b,v in q.items()}
  for m,t,a,b in seq:
   tag=f'n{a}-t{t}'
   if tag not in codes:
    c=bch.code(m,t);assert c['n']==a and c['k']==b
    p=D/f'{tag}-matrix.json';p.write_bytes(bch.canonical(c));codes[tag]=p
    with (D/f'{tag}-decoder.txt').open('w')as f:
     f.write(f'{a} {b} {t} {m} {c["primitive_polynomial"]}\n')
     for key in ('logical_X','logical_Z'):
      masks=[int(v,16)for v in c[key]]
      for i in range(a):
       ls=[j for j,v in enumerate(masks)if v>>i&1];f.write(str(len(ls))+' '+' '.join(map(str,ls))+'\n')
   nxt={basis:tail(v,a,t)for basis,v in cur.items()}
   rr.append({'tag':tag,'n':a,'k':b,'t':t,'distance_lower':2*t+1,'matrix_sha256':sha(codes[tag]),'decoder_sha256':sha(D/f'{tag}-decoder.txt'),'upper_in':{basis:rat(F(v,S))for basis,v in cur.items()},'upper_out':{basis:rat(F(v,S))for basis,v in nxt.items()}});cur=nxt
  for i in range(count):
   want=min(k,remain);remain-=want;rows.append({'inner_blocks':n,'capacity':k,'target_logical':want,'outer_ideal_checks':n-k,'components':rr,'basis_upper':{basis:rat(F(v,S))for basis,v in cur.items()}})
   inner+=n;capacity+=k
   for basis,v in cur.items():bound[basis]+=F(v,S)
 joint=sum(bound.values());assert remain==0 and joint<=TARGET
 # Full inner locations are per-basis; physical slots count a single experiment, not both.
 loc=src['x']['noise_locations'];assert loc==src['z']['noise_locations']
 result={'passed':True,'campaign_id':CAMPAIGN,'scope':'conditional terminal X/Z basis-bit channel composition, R5 optimized native RX/MRX independent noisy inner per-basis circuit memory (not arbitrary input), disjoint independent blocks; ideal outer codeword preparation and classical outer decoding. No physical encoding, outer syndrome/gate execution, live state, or actual hardware; cannot certify active FTQC target.','inner_pins':src,'outer_search_sha256':sha(D/'search.json'),'target_logical':N,'logical_capacity':capacity,'inner_blocks':inner,'physical_inner_slots':337*inner,'unpriced_outer_encoding_checks':inner-capacity,'inner_location_counts_per_basis':{k:v*inner for k,v in loc.items()if k!='ticks'},'inner_ticks_if_parallel':loc['ticks'],'upper_by_basis':{b:rat(v)for b,v in bound.items()},'joint_upper':rat(joint),'rounding_scale':S,'tiles':rows,'flag_contract':{'actual_no_flag':True,'unflagged_error_upper':{b:rat(v)for b,v in q.items()},'flag_probability':rat(F(0)),'future_flags_requires_pinned_joint_categories_and_disjoint_location_sets':True}}
 (D/'certificate.json').write_bytes(bch.canonical(result));print('joint',float(joint),'inner slots',337*inner,'inner blocks',inner,flush=True)
if __name__=='__main__':main()
