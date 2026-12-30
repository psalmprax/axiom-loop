"""Independent receipt validation: direct QEC latent enumeration, all 855
product vertices, all exact randomized LP primal/dual certificates. Does not
import rectangular_qec, qec_model, qec_robust or preceding peer oracle."""
import json,itertools,hashlib,time,math
from fractions import Fraction as F
from pathlib import Path
D=Path(__file__).parent;prior=D.parents[1]/'bridge1000000/integration/qec-robust-receipt.json';target=D/'rectangular-qec-receipt.json'
CMD=(0,1,2,4);STD=(0,4,1,2);YS=((0,0),(0,1),(1,0),(1,1))
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def decode(a):return tuple(a[str(y)]for y in YS)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def onehot(c):return [F(z==c[y])for y in range(4)for z in CMD]
def cells(ep,fp,r):
 # Reconstruct each latent (data pattern, two report flips, recovery result)
 # contribution from exact Bernoulli omission event. Integer common scale.
 den=math.lcm(*(x.denominator for x in ep))*math.lcm(*(x.denominator for x in fp))*r.denominator
 W={}
 for y in range(4):
  for c in CMD:W[y,c]=[0,0]
 for e,z in itertools.product(range(8),range(4)):
  s0=((e&1)^((e>>1)&1));s1=(((e>>1)&1)^((e>>2)&1))
  y=2*(s0^(z>>1))+(s1^(z&1))
  wt=ep[e]*fp[z]*den
  for c in CMD:
   for fail,pr in [(0,1-r),(1,r)]:
    residual=e^(0 if fail else c);w=wt*pr;assert w.denominator==1
    W[y,c][0]+=int(w)*(residual==0);W[y,c][1]+=int(w)*(residual.bit_count()>=2)
 return W,den
def rows(M):
 C,d=M
 return [[F(C[y,c][k],d)for y in range(4)for c in CMD]for k in range(2)]
def deterministic(M,c):
 C,d=M
 return tuple(F(sum(C[y,z][k]for y,z in enumerate(c)),d)for k in range(2))
def randomized(M,p):return tuple(dot(row,p)for row in rows(M))
def good(v,baseline):return v[0]>=baseline[0] and v[1]<=baseline[1]
def main():
 t=time.time();old=json.load(open(prior));R=json.load(open(target));assert sha(prior)==R['prior_sha256'];total=oldbad=dw=rw=rb=duals=mixtures=0;averages=[F(0)]*3;out=[]
 for i,(o,r)in enumerate(zip(old['rows'],R['rows'])):
  assert r['family']==i
  ep=[list(map(F,z['data_error_pattern_probs']))for z in o['noise_profiles']];fp=[list(map(F,z['report_flip_pattern_probs']))for z in o['noise_profiles']]
  r0=F(o['correction_failure']);rs=sorted({max(F(0),r0-F(1,20)),r0,min(F(1),r0+F(1,20))});assert rs==list(map(F,r['failure_bounds']))
  vertex=list(itertools.product(range(3),range(3),range(len(rs))));M=[cells(ep[a],fp[b],rs[c])for a,b,c in vertex];assert len(M)==r['vertices']
  det=tuple(r['deterministic_policy']);rnd=list(map(F,r['randomized_policy']));assert all(z in CMD for z in det)and len(rnd)==16 and min(rnd)>=0
  assert all(sum(rnd[4*y:4*y+4])==1 for y in range(4))
  bas=[deterministic(m,STD)for m in M];dv=[deterministic(m,det)for m in M];rv=[randomized(m,rnd)for m in M]
  for a,b,c,z in zip(bas,dv,rv,r['vertex_receipts']):
   assert [list(a),list(b),list(c)]==[list(map(F,x))for x in z] and good(b,a)and good(c,a)
  # Recompute previous robust policy on expanded product vertices.
  prev=decode(o['policy']);bad=sum(not good(deterministic(m,prev),a)for m,a in zip(M,bas));assert bad==r['old_policy_regressing_vertices'];oldbad+=bad
  # independently enumerate every admissible deterministic policy.
  best=None
  for cs in itertools.product(CMD,repeat=4):
   vals=[]
   for m,a in zip(M,bas):
    w=deterministic(m,cs)
    if not good(w,a):break
    vals.append(w)
   if len(vals)!=len(M):continue
   key=(min(a for a,b in vals),sum(a for a,b in vals),-max(b for a,b in vals),tuple(-c for c in cs))
   if best is None or key>best[0]:best=(key,cs)
  assert best is not None and best[1]==det
  aa,dd,rr=(min(v[0]for v in x)for x in (bas,dv,rv));assert [aa,dd,rr]==list(map(F,[r['baseline_worst'],r['deterministic_worst'],r['randomized_worst']]))
  assert rr>=dd>=aa
  # Fresh independently mixed marginal and omission-rate law, compare
  # direct full latent enumeration to multilinear vertex expansion.
  for wa,wb,wc in [([F(2,7),F(1,7),F(4,7)],[F(1,5),F(3,5),F(1,5)],F(2,3)),([F(3,13),F(5,13),F(5,13)],[F(1,7),F(5,7),F(1,7)],F(4,9)),([F(1,8),F(3,8),F(4,8)],[F(7,11),F(3,11),F(1,11)],F(3,5))]:
   wr=[F(0)]*len(rs);wr[0]=1-wc;wr[-1]+=wc
   E0=[sum(wa[j]*ep[j][k]for j in range(3))for k in range(8)]
   F0=[sum(wb[j]*fp[j][k]for j in range(3))for k in range(4)]
   rn=sum(a*b for a,b in zip(wr,rs));mix=cells(E0,F0,rn)
   coeff=[wa[a]*wb[b]*wr[c]for a,b,c in vertex]
   vals=[deterministic(mix,STD),deterministic(mix,det),randomized(mix,rnd)]
   for fresh,vs in zip(vals,(bas,dv,rv)):
    assert fresh==tuple(sum(w*z[k]for w,z in zip(coeff,vs))for k in range(2))
   assert good(vals[1],vals[0])and good(vals[2],vals[0]);mixtures+=1
  cert=r['lp_certificate'];verified=False
  assert cert and F(cert['certified_primal_worst'])==rr
  if cert and cert['dual_y'] is not None:
   # Exact primal/dual row construction, maximize t encoded minimize -t.
   # For each vertex: -a.p <= -baseline_a, b.p <= baseline_b, t-a.p <=0.
   A=[];B=[]
   for m,(x,y)in zip(M,bas):
    ar,br=rows(m);A.append([-v for v in ar]+[F(0)]);B.append(-x)
    A.append(br+[F(0)]);B.append(y)
    A.append([-v for v in ar]+[F(1)]);B.append(F(0))
   E=[[F(j//4==i)if j<16 else F(0) for j in range(17)]for i in range(4)]
   h=[F(1)]*4;c=[F(0)]*16+[F(-1)]
   y=list(map(F,cert['dual_y']));z=list(map(F,cert['dual_z']));x=rnd+[F(cert['certified_primal_worst'])]
   assert len(y)==len(A)and len(z)==4
   assert min(x)>=0 and all(dot(a,x)<=b for a,b in zip(A,B))and all(dot(e,x)==v for e,v in zip(E,h))
   assert max(y)<=0
   assert all(sum(l*a[j]for l,a in zip(y,A))+sum(l*a[j]for l,a in zip(z,E))<=c[j]for j in range(17))
   lb=dot(B,y)+dot(h,z);upper=-lb;assert upper==F(cert['exact_dual_upper_bound']) and rr<=upper
   verified=(lb==dot(c,x) and x[-1]==rr)
   assert verified==cert['exact_global_randomized_optimality'];duals+=verified
  total+=len(M);dw+=dd>aa;rw+=rr>aa;rb+=rr>dd;averages=[a+b for a,b in zip(averages,[aa,dd,rr])]
  out.append(dict(family=i,vertices=len(M),deterministic_oracle_exact=True,all_vertex_rates_exact=True,prior_policy_regressions=bad,exact_primal_dual=verified))
 assert total==R['product_vertices']==855 and oldbad==R['old_policy_regressing_vertices']==33 and duals==R['exact_randomized_lp_dual_certificates']==15
 assert (dw,rw,rb)==(R['strict_deterministic_wins'],R['strict_randomized_wins'],R['randomized_beats_deterministic'])
 assert [a/len(out)for a in averages]==list(map(F,R['mean_worst_restoration']))
 result=dict(receipt_sha256=sha(target),prior_sha256=sha(prior),families=len(out),all_855_product_vertices_independently_verified=total,metric_replays=total*3,deterministic_policy_oracles=len(out)*256,old_policy_regressing_vertices=oldbad,exact_primal_dual_certificates=duals,strict_deterministic_wins=dw,strict_randomized_wins=rw,randomized_beats_deterministic=rb,new_vertex_regressions=0,fresh_independent_rectangular_mixture_checks=mixtures,all_32_primal_worst_values_exact=True,all_means_exact=True,seconds=time.time()-t,rows=out)
 (D/'peer-rectangle.json').write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items()if k!='rows'})
if __name__=='__main__':main()
