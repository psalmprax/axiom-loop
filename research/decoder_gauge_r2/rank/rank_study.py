"""Exact bounded mixed-place and direct-product rank investigation.
Use receipts generated in isolated workspace; replay commands are documented.
"""
from pathlib import Path
import hashlib,json,itertools,subprocess,random,sys
from portfolio import *
import place_search as ps
import binary_places as bp
P=Path(__file__).parent

def sha(x):return hashlib.sha256(Path(x).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def ints(s):
 x=s.split();return {x[i]:int(x[i+1])for i in range(0,len(x),2)}
def basis(ms):
 B={}
 for x in ms:
  while x:
   i=x.bit_length()-1
   if i in B:x^=B[i]
   else:B[i]=x;break
 return B

def mat(v,d=12):return sum(((v>>i&1)*(v>>j&1))<<n for n,(i,j)in enumerate((i,j)for i in range(d)for j in range(i,d)))
def expected(T):
 x=[{1<<i}for i in range(36)]
 for i in range(12):
  for j in range(12):
   for k in range(12):
    if T[i][j]>>k&1:x[24+k].add((1<<i)|(1<<(12+j)))
 return x

def anf(gs):
 x=[{1<<i}for i in range(36)]
 for op,*q in gs:
  if op=='CX':x[q[1]]^=x[q[0]]
  elif op=='CCX':
   t=set()
   for a in x[q[0]]:
    for b in x[q[1]]:
     v=a|b
     if v in t:t.remove(v)
     else:t.add(v)
   x[q[2]]^=t
  else:raise ValueError(op)
 return x

def gates(ts):
 g=[]
 for a,b,c in ts:
  p,q,r=[(z&-z).bit_length()-1 for z in (a,b,c)]
  pre=[['CX',i,p]for i in range(12)if i!=p and a>>i&1]+[['CX',12+i,12+q]for i in range(12)if i!=q and b>>i&1]+[['CX',24+r,24+i]for i in range(12)if i!=r and c>>i&1]
  g+=pre+[['CCX',p,12+q,24+r]]+pre[::-1]
 return g

def literal(gs,x):
 for op,*q in gs:
  if op=='CX':x^=((x>>q[0])&1)<<q[1]
  else:x^=((x>>q[0])&(x>>q[1])&1)<<q[2]
 return x

def classes():
 F=[lin(ps.emb,a)for a in range(8)];degree=set(w for w in range(4096)if all(powr(w,8**k)!=w for k in (1,2)));assert len(degree)==4032
 M=[]
 for a,b,c,d in itertools.product(F,repeat=4):
  if mul(a,d)^mul(b,c)==0:continue
  if next(x for x in (a,b,c,d)if x)!=1:continue
  M.append((a,b,c,d))
 assert len(M)==504
 rows=[];checks=0
 while degree:
  w=min(degree);vals=set()
  for a,b,c,d in M:
   y=mul(c,w)^d;assert y
   x=mul(mul(a,w)^b,powr(y,4094));assert mul(x,y)==mul(a,w)^b
   vals|={powr(x,2**k)for k in range(12)};checks+=12
  assert vals<=degree;degree-=vals;rows.append((w,len(vals)))
 assert rows==[(2,3024),(18,1008)]
 return rows,checks

def verify_native(output):
 fixture=json.loads((P/'rank-r6-fixture.json').read_text());assert sha(P/'rank-r6-fixture.json')=='746ed1788503a0382a575d8c851f6a7adae7dcd24f54d5052b3f66bb676fff47'
 exe=output/'verify_rank';subprocess.run(['g++','-O3','-std=c++17',str(P/'verify_rank.cpp'),'-o',str(exe)],check=True)
 rows=[];reps={z['w']:z for z in ps.instances()if z['w']in(2,18)};assert len(reps)==2
 for w,z in reps.items():
  ts,rs=ps.make_terms(z,[0]*64);assert len(ts)==42
  # Independently determine full nine-point rank-one span and pairwise map labels.
  masks=[];iv=z['iv']
  for a in range(9):
   ev=[c>>9 if a==8 else xor(mul(c>>(3*i)&7,powr(a,i,11),11)for i in range(4))for c in iv]
   masks += [sum(((c&x).bit_count()&1)<<i for i,x in enumerate(ev))for c in range(1,8)]
  assert len(set(masks))==63 and len(basis([mat(x)for x in masks]))==48
  f=output/f'candidate-{w}.txt';f.write_text(''.join(f'{a} {b} {c}\n'for a,b,c in ts));raw=subprocess.check_output([str(exe),str(f)],text=True);pv=ints(raw);assert pv['pairs']==4096**2 and pv['mismatches']==0
  for br in fixture['rows']:
   old=br['payload'];field=old['field'];chart=lambda a,cols:sum(((a&v).bit_count()&1)<<i for i,v in enumerate(cols));actual=[[chart(a,field['left_to_poly']),chart(b,field['right_to_poly']),lin(field['poly_to_out'],c)]for a,b,c in ts];g=gates(actual);assert anf(g)==expected(old['source_tensor']);assert anf(old['gates'])==expected(old['source_tensor'])
   rng=random.Random(310731111+w*2+br['label']);errors=0
   for _ in range(2048):
    a,b,c=[rng.randrange(4096)for i in range(3)];x=a|(b<<12)|(c<<24);v=lin(field['poly_to_out'],mul(lin(field['left_to_poly'],a),lin(field['right_to_poly'],b)));errors+=literal(g,x)!=(x^(v<<24))
   assert errors==0 and anf(g[1:])!=expected(old['source_tensor'])
   rows.append(dict(generator=w,label=br['label'],actual_resources=old['resources'],candidate_resources=dict(ccx=42,cx=len(g)-42,width=36,scratch=0),all_dirty_states_exact=2**36,fresh_dirty_replays=2048,errors=errors,independent_full_field_pairs=pv['pairs'],gate_sha256=digest(g),omission_control_refused=True,admitted=False))
 exe.unlink();return rows

def run_study(repos):
 output=Path(repos['study_output']);output.mkdir(parents=True,exist_ok=True)
 assert all((P/x).is_file()for x in ['place2.log','product-pair.log','product-flip.log','anneal2.log','plane.log','binary-place.log'])
 cl,checks=classes();places=[ints(x)for x in (P/'place2.log').read_text().splitlines()];assert [p['generator']for p in places]==[2,18]and all(p['minimum']==42 and p['max_partial']==0 and p['leaves']==27998208 for p in places)
 paired=[ints(x)for x in (P/'product-pair.log').read_text().splitlines()[1:]];assert len(paired)==6 and all(not p['feasible']for p in paired)
 mixed=[ints(x)for x in (P/'binary-place.log').read_text().splitlines()];assert len(mixed)==6 and all(p['lower_minimum']==45 for p in mixed)
 local=[bp.local_rank_cost(d)for d in range(1,6)];assert local==[[0,1],[0,2,3],[0,3,5,6],[0,4,6,8,9],[0,5,8,10,11,12]]
 neutral=ints((P/'plane.log').read_text());anneal=ints((P/'anneal2.log').read_text());asym=ints((P/'product-flip.log').read_text());assert neutral['best']==42 and anneal['best']==42 and asym['best']==12
 native=verify_native(output)
 sources=[{'path':x,'sha256':sha(P/x)}for x in ('portfolio.py','place_search.py','place_exact.cpp','binary_places.py','binary_places.cpp','product_pair.cpp','product_flip.cpp','plane_walk.cpp','plane_anneal.cpp','rank-r6-fixture.json','verify_rank.cpp','place2.log','binary-place.log','product-pair.log','product-flip.log','plane.log','anneal2.log')]
 out=dict(passed=True,scope='Exact binary symmetric tensor rank obstruction in all nine-place GF8 interpolation supports (rank 42 minimum), exact symmetric direct-product rank 12 (GF8×GF8), mixed binary CRT projected-place bound 45 (fixed polynomial chart, one quintic redundant place), and executed bounded stochastic searches. No global GF4096 tensor rank, quantum advantage or full decoder promotion.',sources=sources,projective_frobenius_classes=cl,projective_transport_checks=checks,places=places,place_bases=sum(p['leaves']for p in places),paired=paired,paired_bases=sum(p['independent_bases']for p in paired),mixed_binary_places=mixed,mixed_bases=sum(p['leaves']for p in mixed),local_projected_rank_costs=local,mixed_degree5_cost_status='optimistic Griesmer lower bound',plane_neutral=neutral,plane_anneal=anneal,paired_asymmetric=asym,native=native,ccx_reduction=0)
 (output/'rank-study-result.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n');return out
if __name__=='__main__':
 print(run_study({'study_output':str(P/'receipt')})['passed'])
