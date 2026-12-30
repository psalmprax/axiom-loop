"""Independent compact ledger and exact semantic witness audit, standard Python."""
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
import json,csv,hashlib,math
P=Path(__file__).parent
DOMAINS=['boolean','counting','probability','rational','amplitude','minplus']
INF=1000000000
def entry(d,b,s):
 if d==0:return [b,0]
 if d in (1,2):return [1+b,0]
 if d==3:return [(-2 if s%3==0 else 2)if b else (-1 if s%2 else 1),0]
 if d==4:return [(-1 if s%2 else 1),1]if b else [1,-1 if s%3==0 else 0]
 return [(INF if s%4==0 else s%5+3)if b else s%5-2,0]
def decode(d,v,den):
 a,b=v
 if d==0:return bool(a)
 if d==1:return a
 if d in (2,3):return F(a,den)
 if d==4:return F(a,den),F(b,den)
 return None if a==INF else F(a,2)
def add(d,a,b):
 if d==0:return a or b
 if d==4:return a[0]+b[0],a[1]+b[1]
 if d==5:return b if a is None else a if b is None else min(a,b)
 return a+b
def mul(d,a,b):
 if d==0:return a and b
 if d==4:return a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]
 if d==5:return None if a is None or b is None else a+b
 return a*b
def zero(d):return (F(0),F(0))if d==4 else None if d==5 else False if d==0 else 0
def one(d):return (F(1),F(0))if d==4 else 0 if d==5 else True if d==0 else 1
def agg(d,terms):
 a=zero(d)
 for b in terms:a=add(d,a,b)
 return a
def prod(d,terms):
 a=one(d)
 for b in terms:a=mul(d,a,b)
 return a
def trace(d,g):
 g=[[decode(d,v,2)for v in t]for t in g];t=[]
 for j in range(3):
  a,b=g[2*j:2*j+2];t.append([agg(d,[a[2*x+z]for x in range(2)])for z in range(2)])
  t.append([agg(d,[mul(d,a[2*x+z],b[2*z+y])for z in range(2)for x in range(2)])for y in range(2)])
 t.append([prod(d,[t[1][y],t[3][y],t[5][y],g[6][y]])for y in range(2)])
 # Direct independent full joint enumeration, never uses t.
 direct=[]
 for y in range(2):
  terms=[]
  for mask in range(64):
   vals=[]
   for j in range(3):x=(mask>>(2*j))&1;z=(mask>>(2*j+1))&1;vals.extend([g[2*j][2*x+z],g[2*j+1][2*z+y]])
   vals.append(g[6][y]);terms.append(prod(d,vals))
  direct.append(agg(d,terms))
 assert direct==t[-1]
 return t
def closure(a,b=None):
 leaves={a}if b is None else {a,b};m=0
 for j in range(3):
  if 2*j in leaves:m|=1<<(2*j)
  if leaves.intersection({2*j,2*j+1}):m|=1<<(2*j+1)
 if leaves:m|=64
 return m
def work(m):return sum(w for j,w in enumerate((2,6,2,6,2,6,6))if m>>j&1)
def mask_for(i):
 a=(i>>2)%7;b=(a+1+((i>>5)%6))%7
 x,y,z=closure(a,b),closure(a),closure(b)
 return [x.bit_count(),y.bit_count()+z.bit_count(),7,work(x),work(y)+work(z),30]
def prefix(a):
 # p,q periods 28 and 192; lcm=1344. Counts independent of producer and table values.
 period=1344;terms=[mask_for(i)for i in range(period)];total=[sum(t[j]for t in terms)for j in range(6)]
 return [a//period*total[j]+sum(t[j]for t in terms[:a%period])for j in range(6)]
def main():
 rows=list(csv.DictReader((P/'blocks.tsv').open(),delimiter='\t'));assert len(rows)==180
 all_tot=Counter();domain_tot=[Counter()for _ in range(6)];cols=['batch_nodes','seq_nodes','fresh_nodes','batch_work','seq_work','fresh_work']
 for j,r in enumerate(rows):
  d=j//30;a=(j%30)*100000;b=a+100000;start=64000000+d*3000000+a;end=start+100000
  assert [int(r[k])for k in ('domain','start_id','end_id_exclusive')]==[d,start,end]
  assert int(r['executed'])==100000 and int(r['failed'])==0 and int(r['fresh_checks'])==100000 and int(r['old_checks'])==100000
  exp=[max(0,min(b,y)-max(a,x))for x,y in [(0,1800000),(1800000,2400000),(2400000,3000000)]]
  assert [int(r[k])for k in ('pass','counterexample','refused')]==exp
  direct=2*((b-1)//1024-(a-1)//1024);assert int(r['direct_checks'])==direct
  assert int(r['strict_batch_vs_seq'])==exp[0]
  aa=min(a,1800000);bb=min(b,1800000);x,y=prefix(aa),prefix(bb);assert [int(r[k])for k in cols]==[v-u for u,v in zip(x,y)]
  assert all(0<=int(r[k],16)<2**64 for k in ('input_checksum','output_checksum'))
  for k in ('executed','pass','counterexample','refused','failed','fresh_checks','old_checks','direct_checks','strict_batch_vs_seq',*cols):all_tot[k]+=int(r[k]);domain_tot[d][k]+=int(r[k])
 assert all_tot['executed']==18000000 and all_tot['pass']==10800000 and all_tot['counterexample']==3600000 and all_tot['refused']==3600000
 witnesses=[json.loads(x)for x in (P/'witnesses.jsonl').open()];assert len(witnesses)==108
 for r in witnesses:
  d=r['domain'];i=r['local_index'];key=i|((((i*2654435761)&0xffffffff)>>28)<<22)
  assert key==r['key'] and r['batch_domain']==d and r['attack_mode']==(-1 if i<1800000 else i%4 if i<2400000 else i%7)
  old=[[entry(d,(key>>(4*j+z))&1,4*j+z)for z in range(2 if j==6 else 4)]for j in range(7)];assert old==r['old']
  new=[list(t)for t in old];p=(i>>2)%7;q=(p+1+((i>>5)%6))%7
  assert [e['factor']for e in r['edits']]==[p,q]
  nk=key
  for e,pos in zip(r['edits'],[(i>>8)%len(old[p]),(i>>11)%len(old[q])]):
   j=e['factor'];assert e['expected']==old[j];nk^=1<<(4*j+pos);new[j]=list(old[j]);new[j][pos]=entry(d,(nk>>(4*j+pos))&1,4*j+pos);assert e['replacement']==new[j]
  assert nk==r['new_key'] and new==r['new'];assert r['mask']==closure(p,q) and r['work']==work(closure(p,q))
  for g,native in [(old,r['old_trace']),(new,r['new_trace'])]:
   actual=trace(d,g);den=[2,4,2,4,2,4,128]
   assert actual==[[decode(d,v,den[j])for v in t]for j,t in enumerate(native)]
   if d==2:
    assert sum(actual[-1])>0;assert sum(x/sum(actual[-1])for x in actual[-1])==1
  assert r['status']==('pass'if i<1800000 else 'counterexample'if i<2400000 else 'refused')
 out={'blocks_verified':len(rows),'all_ranges_exact_disjoint':True,'actual_input_injectivity_proof':'first22 actual factor bits equal unique domain-local index; typed domain disjoint; no metadata nonce','totals':dict(all_tot),'domain_totals':{k:dict(v)for k,v in zip(DOMAINS,domain_tot)},'independent_periodic_work_and_node_counts_all_blocks':True,'witnesses_exact_python_fraction_and_full_64_assignment_oracle':len(witnesses),'literal_old_and_new_witness_replays':2*len(witnesses),'batch_vs_seq_work_saved':all_tot['seq_work']-all_tot['batch_work'],'batch_vs_fresh_work_saved':all_tot['fresh_work']-all_tot['batch_work'],'batch_vs_seq_saved_fraction':(all_tot['seq_work']-all_tot['batch_work'])/all_tot['seq_work'],'batch_vs_fresh_saved_fraction':(all_tot['fresh_work']-all_tot['batch_work'])/all_tot['fresh_work'],'blocks_sha256':hashlib.sha256((P/'blocks.tsv').read_bytes()).hexdigest(),'witnesses_sha256':hashlib.sha256((P/'witnesses.jsonl').read_bytes()).hexdigest()}
 (P/'summary.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='domain_totals'})
if __name__=='__main__':main()
