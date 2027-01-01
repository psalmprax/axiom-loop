"""Finite-field Frobenius descent obstruction for symmetric GF4096 multiplication masks.
No claim of a general Langlands correspondence, absolute shtuka or global tensor-rank bound.
"""
from pathlib import Path
import hashlib,itertools,json,random,subprocess,sys,tempfile
P=Path(__file__).resolve().parent
MOD=0x1053
BASE_SHA='81af6bc96c766fd30ab20e1c862848c447836a961f1a96df7ba0c258cccd98d2'

def mul(a,b):
 c=0
 while b:
  if b&1:c^=a
  b>>=1;a<<=1
  if a&4096:a^=MOD
 return c

def independently_mul(a,b):
 z=0
 for i in range(12):
  if b>>i&1:z^=a<<i
 while z>=4096:z^=MOD<<(z.bit_length()-13)
 return z

def tr(a):
 x=0
 for _ in range(12):x^=a;a=mul(a,a)
 assert x in (0,1)
 return x

def orbit(a):
 r=[a];b=mul(a,a)
 while b!=a:r.append(b);b=mul(b,b)
 return r

def orbits():
 seen=set();big=[];small=[]
 for a in range(1,4096):
  if a not in seen:
   o=orbit(a);seen.update(o);(big if len(o)==12 else small).append(o)
 assert len(seen)==4095
 return big,small

def mask(a):return sum(tr(mul(a,1<<i))<<i for i in range(12))
COORDS=[(i,j)for i in range(12)for j in range(i,12)]
def matrix(v):return sum(((v>>i&1)*(v>>j&1))<<k for k,(i,j)in enumerate(COORDS))
def target(h):return sum(tr(mul(h,mul(1<<i,1<<j)))<<k for k,(i,j)in enumerate(COORDS))
def add(B,x,tag):
 while x:
  j=x.bit_length()-1
  if j in B:y,t=B[j];x^=y;tag^=t
  else:B[j]=(x,tag);return True
 return False

def solve(B,x):
 tag=0
 while x:
  j=x.bit_length()-1
  if j not in B:return None
  y,t=B[j];x^=y;tag^=t
 return tag

def basis(ms):
 B={}
 for i,m in enumerate(ms):add(B,m,1<<i)
 return B

def rem(B,x):
 for i in sorted(B,reverse=True):
  if x>>i&1:x^=B[i][0]
 return x

def linear(cols,x):
 z=0
 for i,c in enumerate(cols):
  if x>>i&1:z^=c
 return z

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def intpairs(x):return {x[i]:int(x[i+1])for i in range(0,len(x),2)}
def run(cmd,stdout,stderr=None):
 with Path(stdout).open('w')as f:
  if stderr:
   with Path(stderr).open('w')as e:subprocess.run(list(map(str,cmd)),check=True,stdout=f,stderr=e,text=True)
  else:subprocess.run(list(map(str,cmd)),check=True,stdout=f,text=True)

def make_gates(terms):
 g=[]
 for a,b,c in terms:
  p,q,r=[(z&-z).bit_length()-1 for z in (a,b,c)]
  pre=[['CX',i,p]for i in range(12)if i!=p and a>>i&1]+[['CX',12+i,12+q]for i in range(12)if i!=q and b>>i&1]+[['CX',24+r,24+i]for i in range(12)if i!=r and c>>i&1]
  g+=pre+[['CCX',p,12+q,24+r]]+pre[::-1]
 return g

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

def expected(tensor):
 x=[{1<<i}for i in range(36)]
 for i in range(12):
  for j in range(12):
   for k in range(12):
    if tensor[i][j]>>k&1:x[24+k].add((1<<i)|(1<<(12+j)))
 return x

def literal(gs,x):
 for op,*q in gs:
  if op=='CX':x^=((x>>q[0])&1)<<q[1]
  else:x^=((x>>q[0])&(x>>q[1])&1)<<q[2]
 return x

def run_study(repos):
 output=Path(repos['study_output']);output.mkdir(parents=True,exist_ok=True)
 base=P/'langlands-frob-r6-fixture.json';assert sha(base)==BASE_SHA
 baseline=json.loads(base.read_text());sources=[{'path':base.name,'sha256':sha(base),'scope':'frozen R6 native tensor payloads, complete original receipt hash in fixture'}]
 for slug,path in [('axiom-gtc','src/axiom_gtc/axiom_ir_ff.py'),('science','apedp_dyn/axiom_ir_certificate.py')]:
  root=Path(repos[slug]);sys.path.insert(0,str(root/'src'if slug=='axiom-gtc'else root));sources.append({'repository':'psalmprax/'+slug,'path':path,'sha256':sha(root/path),'revision':subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()})
 from axiom_gtc import axiom_ir_ff as gtc
 from apedp_dyn import axiom_ir_certificate as ap
 big,small=orbits();shorts=[a for o in small for a in o];masks={a:mask(a)for a in range(4096)};assert len(set(masks.values()))==4096
 A={a:matrix(masks[a])for a in range(1,4096)};SB=basis([A[a]for a in shorts]);assert len(SB)==28 and len(big)==335 and len(shorts)==75
 h=next(o[0]for o in big if len(basis(o))==12);T=target(h);assert h==2050 and solve(SB,T)is None
 tt=[rem(SB,target(x))for x in orbit(h)];assert len(basis(tt))==12
 # Independent polynomial oracle and semilinear trace adjoint. Frob dual inverse is essential.
 elementary=0
 for a in range(4096):
  assert independently_mul(a,a)==mul(a,a)
  for i in range(12):
   z=1<<i;assert independently_mul(a,z)==mul(a,z);assert tr(mul(mul(a,a),mul(z,z)))==tr(mul(a,z));elementary+=1
 with tempfile.TemporaryDirectory(prefix='langlands-frob-rank-')as tmp:
  w=Path(tmp)
  for name in ('frob_rank','closure','verify_products','omissions'):
   subprocess.run(['g++','-O3','-std=c++17',str(P/(name+'.cpp')),'-o',str(w/name)],check=True)
  run([w/'frob_rank',output/'frob-positive.txt'],output/'frob.log',output/'frob-progress.log')
  lines=(output/'frob.log').read_text().splitlines();stat=intpairs(lines[-1].split());assert stat==dict(singles=335,pairs=55945,triples=6209895,positive1=0,positive2=0,positive3=22)
  posit=[list(map(int,l.split()[1:]))for l in (output/'frob-positive.txt').read_text().splitlines()];assert len(set(map(tuple,posit)))==len(posit)==22
  # Independent positive and negative C++ screen sample (all positives + deterministic random negatives).
  rng=random.Random(3107362031);sets=list(map(tuple,posit));excluded=set(sets)
  while len(sets)<len(posit)+2048:
   sample=tuple(sorted(rng.sample(range(335),3)))
   if sample not in excluded:sets.append(sample);excluded.add(sample)
  proj={a:rem(SB,A[a])for a in range(1,4096)}
  for i,ids in enumerate(sets):
   B=basis([proj[a]for j in ids for a in big[j]]);assert (solve(B,rem(SB,T))is not None)==(i<len(posit))
  # Stable subsets <=44: all short orbit profiles ≤8, incl empty.
  profiles=[]
  for sel in range(1<<len(small)):
   ids=[i for i in range(len(small))if sel>>i&1];wt=sum(len(small[i])for i in ids)
   if wt<=8:profiles.append((wt,ids))
  assert len(profiles)==69
  stable=0;rows=[];short_quotients=[]
  # The dimension of a primitive span is not a minimum support bound. Solve
  # all compatible omission constraints in its small relation nullspace.
  with (output/'omissions-input.txt').open('w')as f:
   for num,ids in enumerate(posit):
    prim=[a for i in ids for a in big[i]];PB=basis([A[a]for a in prim]);assert len(PB)==36
    for wt,s in profiles:
     B=basis([A[a]for a in prim]+[A[a]for i in s for a in small[i]]);assert solve(B,T)is None;stable+=1
    QB={};null=[]
    for i,a in enumerate(prim):
     x=proj[a];tag=1<<i
     while x:
      j=x.bit_length()-1
      if j in QB:y,t=QB[j];x^=y;tag^=t
      else:QB[j]=(x,tag);break
     if not x:null.append(tag)
    particular=[solve(QB,t)for t in tt];assert None not in particular
    labels=[(sum((v>>i&1)<<j for j,v in enumerate(null)),sum((v>>i&1)<<j for j,v in enumerate(particular)))for i in range(36)]
    assert len(set(labels))==36 and (0,0)not in labels and len(null)<=5 and len(QB)+len(null)==36
    f.write(f'{num} {len(null)} 36\n'+''.join(f'{a} {b}\n'for a,b in labels))
    rr=[rem(PB,target(x))for x in orbit(h)];R=basis(rr);sr=[rem(PB,A[a])for a in shorts];inside=sum(solve(R,x)is not None for x in sr)
    short_quotients.append((rr,sr))
    rows.append(dict(id=num,full_orbits=ids,representatives=[big[i][0]for i in ids],primitive_span_rank=len(QB),target_short_dimension=len(R),short_masks_inside_target=inside))
  run([w/'omissions',output/'omissions-input.txt'],output/'omissions.log')
  omissions=[]
  for l in (output/'omissions.log').read_text().splitlines():
   t=l.split();num=int(t[0]);stats=intpairs(t[1:]);assert num==len(omissions)and stats['leaves']>0;omissions.append(stats)
  assert len(omissions)==22
  with (output/'closure-input.txt').open('w')as f:
   for row,(rr,sr),st in zip(rows,short_quotients,omissions):
    pr=36-st['max_omissions'];cap=41-pr;row.update(omissions=st,primitive_minimum=pr,lower_bound=pr+row['target_short_dimension']+(row['short_masks_inside_target']==0),short_cap=cap)
    if row['lower_bound']>41:row['status']='dimension-excluded';continue
    f.write(f'{row["id"]} {len(shorts)} {len(rr)} {cap}\n')
    for x in rr+sr:f.write(f'{x>>64} {x&((1<<64)-1)}\n')
  run([w/'closure',output/'closure-input.txt'],output/'closure.log',output/'closure-witnesses.txt')
  closure=[]
  for l in (output/'closure.log').read_text().splitlines():
   t=l.split();num=int(t[0]);pairs=t[1:t.index('basis')]if 'basis'in t else t[1:];stats=intpairs(pairs);closure.append(stats);rows[num]['closure']=stats;rows[num]['status']='short-excluded'if stats['min']<0 else 'refine-exact'
  assert len(closure)==11 and sum(z['feasible']for z in closure)==150
  witnesses=sorted(set((output/'closure-witnesses.txt').read_text().splitlines()));assert len(witnesses)==2
  native=[]
  for index,l in enumerate(witnesses):
   num,*si=map(int,l.split());row=rows[num];prim=[a for i in posit[num]for a in big[i]];ss=[shorts[i]for i in si];assert len(ss)==row['closure']['min']==row['short_cap']==9
   u=prim+ss;B=basis([A[a]for a in u]);assert len(B)==45
   # Unique coefficients: all masks mandatory. Certify full tensor independently.
   trace_inverse={v:a for a,v in masks.items()};co=[solve(B,target(trace_inverse[1<<i]))for i in range(12)];assert None not in co
   used=0
   for c in co:used|=c
   assert used==(1<<45)-1
   terms=[[masks[a],masks[a],sum((z>>j&1)<<i for i,z in enumerate(co))]for j,a in enumerate(u)];assert len(terms)==45 and all(z[2]for z in terms)
   row['status']='exact-required-45';row['mandatory_primitive']=36;row['mandatory_short']=9
   termfile=output/f'candidate-{index}-terms.txt';termfile.write_text('\n'.join(' '.join(map(str,z))for z in terms)+'\n')
   run([w/'verify_products',termfile],output/f'candidate-{index}-products.log');pv=intpairs((output/f'candidate-{index}-products.log').read_text().split());assert pv['pairs']==4096**2 and pv['mismatches']==0
   for br in baseline['rows']:
    old=br['payload'];field=old['field'];chart=lambda a,cols:sum(((a&v).bit_count()&1)<<i for i,v in enumerate(cols));actual=[[chart(a,field['left_to_poly']),chart(b,field['right_to_poly']),linear(field['poly_to_out'],c)]for a,b,c in terms];g=make_gates(actual)
    payload=dict(old,terms=actual,gates=g,resources=gtc.gate_resources(g,36));proof=ap.verify_ff(payload);assert proof['status']=='EXACT_FF_ISOTOPY_TENSOR_AND_UNITARY'and anf(g)==expected(old['source_tensor'])
    rng=random.Random(20261231900+index*2+br['label']);panel=[tuple(rng.randrange(4096)for _ in range(3))for _ in range(2048)];errors=0
    for a,b,c in panel:
     x=a|(b<<12)|(c<<24);v=linear(field['poly_to_out'],independently_mul(linear(field['left_to_poly'],a),linear(field['right_to_poly'],b)));errors+=literal(g,x)!=(x^(v<<24))
    assert errors==0
    tamper=dict(payload,gates=g+[['CZ',0,1]]);tamper['resources']=gtc.gate_resources(tamper['gates'],36)
    try:ap.verify_ff(tamper)
    except (ValueError,AssertionError):rejected=True
    else:rejected=False
    assert rejected
    native.append(dict(candidate=index,label=br['label'],resources=payload['resources'],actual_baseline_resources=old['resources'],fresh_dirty_holdout=len(panel),errors=errors,independent_product_pairs=pv['pairs'],all_dirty_assignments_exact=2**36,phase_tamper_refused=rejected,gate_sha256=digest(g),terms=actual,proof=proof,admitted=False,reason='45 CCX versus 42 incumbent'))
 assert all(r['status']!='refine-exact'for r in rows)
 out=dict(passed=True,scope='GF4096 actual source field; exact obstruction on all symmetric masks drawn from at most three complete full Frobenius orbits plus arbitrary proper-subfield masks. No general rank bound or complete decoder superiority.',sources=sources,normal_element=h,whole_short_mask_rank=28,primitive_orbits=len(big),proper_orbits=len(small),whole_orbit_screen=stat,independent_screen_cases=len(sets),trace_adjoint_checks=elementary,stable_short_profiles=len(profiles),stable_refinements=stable,omission_constraint_leaves=sum(z['leaves']for z in omissions),stable_bound=45,relaxed_bound=42,relaxed_candidate_rows=rows,closure_bases=sum(z['nodes']for z in closure),positive_closure_occurrences=sum(z['feasible']for z in closure),distinct_positive_closures=len(witnesses),native_rejected_candidates=native,transfer='No positive CCX saving; actual 889Q kernel ABI unchanged and no complete native splice admitted.')
 (output/'langlands-frob-rank-result.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n');return out
