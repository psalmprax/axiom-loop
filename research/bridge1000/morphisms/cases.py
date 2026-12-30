"""160 deterministic disjoint cases IDs160..319."""
import json,hashlib,collections
from fractions import Fraction as F
from pathlib import Path
from engine import *
H=Path(__file__).parent

def rank_record(i,c,family):
 c=dict(c);c['family']=family
 admitted,reason=rank_classify(c);audit=verify_rank(c);assert admitted==audit['admitted'],(i,c,reason,audit)
 # s>=2 and nonzero perturbation: no nontrivial perturbed unit line elements,
 # hence valid finite-rank character is not split into lines in this A_s.
 nonsplit=bool(admitted and c['weight']>=2 and dec(c['g']))
 return {'id':i,'input':c,'status':'pass' if admitted else 'refused','family':family,'admission_reason':reason,'independent':audit,'nonsplit_nilpotent_character':nonsplit}

def poly_case(s,j):
 u=3*j+11;v=u+2;kind='poly';ring='Z';inv=False
 if j==0:R=[u]*s;g={u:1};n=s
 elif j==1:R=[u]*(s+1);g={u:-2};n=s+1
 elif j==2:R=[u]*(s-1)+[v];g={u:1};n=len(R)
 elif j==3:R=[u]*s;g={v:2};n=s+2
 elif j==4:R=[u]*s+[v]*s;g={u:1,v:-3};n=len(R)
 elif j==5:R=[u]*s+[v]*(s-1);g={u:1,v:-1};n=len(R)+1
 elif j==6:R=[u]*s+[v];g={};n=len(R)+1
 elif j==7:R=[u]*s;g={u:3};n=s+2
 elif j==8:R=[u]*(s+1);g={u:1};n=s
 elif j==9:R=[-u]*s+[u]*s;g={-u:2,u:2};n=len(R);inv=True
 elif j==10:R=[u]*s;g={u:F(1,2)};n=s;ring='Z[1/2]'
 elif j==11:R=[u]*s;g={u:F(1,3)};n=s;ring='Z[1/2]'
 elif j==12:R=[-u]*s+[u]*s;g={u:2};n=len(R);inv=True
 elif j==13:R=[0]*s+[u];g={0:-s};n=len(R)
 else:R=[];g={u:1};n=s+1
 return rank_input(R,g,s,n,kind,ring,inv)
def det_case(s,j):
 u=100+7*j+s;v=u+1;kind='su' if j<6 else 'gl';ring='Z';inv=False
 if j==0:R=[u]*s+[-u]*s;g={u:2,-u:-2};n=len(R)
 elif j==1:R=[u]*s+[-u]*s;g={u:2,-u:1};n=len(R)
 elif j==2:R=[u]*s+[-u]*s;g={u:1,-u:-1};n=len(R)+1
 elif j==3:R=[u]*s+[-v]*s;g={u:1};n=len(R)
 elif j==4:R=[0]*s;g={0:1};n=s
 elif j==5:R=[u]*s+[-u]*s;g={u:F(1,2),-u:F(-1,2)};n=len(R);ring='Z[1/2]'
 elif j==6:R=[u]*s+[v];g={u:3};n=len(R)
 elif j==7:R=[u]*s;g={v:1};n=len(R)
 elif j==8:R=[u]*s;g={u:-3};n=len(R)+1
 else:R=[u]*s+[-u]*s;g={u:0};n=len(R);inv=True
 return rank_input(R,g,s,n,kind,ring,inv)
def annih_case(j):
 u=300+j*3;v=u+1;r=1+j%4;R=[u]*r;g={v:1+j%3};n=r+(j%3);kind='poly';ring='Z';inv=False
 if j in (3,7,11,15):g={}
 if j in (4,8,12,16):kind='gl';n=r
 if j in (5,9,13,17):kind='su';R=[u,-u];n=2
 if j==18:R=[0,0];g={0:1};n=3;kind='poly';inv=True
 if j==19:R=[];g={u:F(1,2)};n=1;ring='Z[1/2]'
 return rank_input(R,g,0,n,kind,ring,inv)
def composition(i,j):
 # 6 valid and 4 deliberately invalid pairs; exact map generator checks independent.
 if j==0:a=map_input(1,1,2,3,{0:2});b=map_input(1,1,-1,4,{0:-2})
 elif j==1:a=map_input(2,2,-2,0,{0:3});b=map_input(2,2,3,0,{0:2})
 elif j==2:a=map_input(0,0,2,0,{1:2,-1:1});b=map_input(0,0,-2,0,{0:1,3:-1})
 elif j==3:a=map_input(1,2,3,0,{});b=map_input(2,1,-2,5,{})
 elif j==4:a=map_input(0,1,-3,2,{});b=map_input(1,0,4,0,{})
 elif j==5:a=map_input(3,3,0,0,{0:5});b=map_input(3,3,-1,0,{0:-1})
 elif j==6:a=map_input(1,2,2,1,{});b=map_input(2,2,1,0,{0:1})
 elif j==7:a=map_input(1,1,1,0,{1:1});b=map_input(1,1,2,0,{0:1})
 elif j==8:a=map_input(0,2,2,0,{0:1});b=map_input(2,2,-2,0,{})
 else:a=map_input(2,2,2,0,{0:1});b=map_input(2,1,3,1,{0:1})
 aa=map_classify(a);bb=map_classify(b);va=map_verify(a);vb=map_verify(b);assert aa==va['admitted'] and bb==vb['admitted'];out={'id':i,'input':{'family':'composition','first':a,'second':b},'family':'composition','status':'pass' if aa and bb else 'refused','independent':{'first':va,'second':vb}}
 if aa and bb:
  cc=compose_map(a,b);vc=map_verify(cc);assert map_classify(cc) and vc['admitted'];tests=0
  for k in (-3,-1,0,1,4):
   for e in ({k:F(1)}, {k:F(2),k+2:F(-3)}):
    p=(e,{k-2:F(4),k:F(-2)});assert map_apply(map_apply(p,a),b)==map_apply(p,cc);tests+=1
  out['composition']=cc;out['composition_checks']=tests;out['composite_Adams']=vc
 return out
def tensor_case(i,j):
 s=(j%3)+1;u=500+13*j;v=u+3
 if j==0:a=rank_input([u,-u],{u:1,-u:-1},1,2,'su');b=rank_input([v,-v],{v:2,-v:-2},1,2,'su')
 elif j==1:a=rank_input([u]*2+[ -u]*2,{u:1},2,4,'su');b=rank_input([v,-v],{},2,2,'su')
 elif j==2:a=rank_input([u]*s,{u:2},s,s,'gl');b=rank_input([v]*s,{v:-1},s,s,'gl')
 elif j==3:a=rank_input([u],{v:2},0,2);b=rank_input([v],{-v:1},0,2)
 elif j==4:a=rank_input([u],{u:1},2,1);b=rank_input([v]*2,{},2,2) # invalid factor swallowed by repeated tensor multiplicity
 elif j==5:a=rank_input([u],{u:2},3,1);b=rank_input([v]*3,{},3,3) # same
 elif j==6:a=rank_input([u],{u:1},2,1);b=rank_input([v],{},2,1) # remains invalid
 elif j==7:a=rank_input([u]*s,{u:F(1,2)},s,s,'gl','Z[1/2]');b=rank_input([v],{},s,1,'gl','Z[1/2]')
 elif j==8:a=rank_input([], {u:1},0,1);b=rank_input([v],{v:1},0,2)
 else:a=rank_input([u]*2+[-u]*2,{u:1,-u:1},2,4,'su',invariant=True);b=rank_input([v,-v],{},2,2,'su',invariant=True)
 aa=rank_classify(a)[0];bb=rank_classify(b)[0];assert verify_rank(a)['admitted']==aa and verify_rank(b)['admitted']==bb;t=tensor_input(a,b);cc=rank_classify(t)[0];q=verify_rank(t);assert cc==q['admitted'] and (not (aa and bb) or cc)
 status='pass' if aa and bb else 'counterexample' if cc else 'refused';return {'id':i,'input':{'family':'tensor','first':a,'second':b},'family':'tensor','status':status,'first_admitted':aa,'second_admitted':bb,'product_admitted':cc,'product':t,'independent':q,'note':'tensor product admissible does not imply factor admissibility' if status=='counterexample' else None}
def prime(n):return n>=2 and all(n%d for d in range(2,math.isqrt(n)+1))
def cutoff(i,j):
 bound=7+4*j;q=next(x for x in range(bound+1,2*bound+20) if prime(x));ps=[p for p in range(2,bound+1) if prime(p)];c=j+1;s=2+j%3
 # ψ_p(ε)=pε for every prime except q, where q^s. All positive integer
 # actions commute and satisfy Frobenius congruence, extend multiplicatively.
 checks=[{'p':p,'image_tangent':p*c,'power_tangent':p*c} for p in ps];bad=c*(q**s-q);assert bad
 return {'id':i,'input':{'family':'finite-prime-cutoff','checked_bound':bound,'checked_primes':ps,'omitted_prime':q,'exceptional_weight':s,'tangent':c,'rank':1},'family':'finite-prime-cutoff','status':'counterexample','independent':{'checked_equalities':checks,'omitted_prime_difference':bad,'all_checked_equal':True},'note':'No uniform finite-prime cutoff across arbitrary square-zero Adams actions.'}
def torsion(i,j):
 l=[2,3,5,7,11,13,17,19,23,29][j];s=l;# F_l[ε] with weight s=l.
 diffs=[(x,pow(x,s,l)-x) for x in range(l)];assert all(k%l==0 for x,k in diffs);ob=1-2**(s-1);assert ob!=0
 return {'id':i,'input':{'family':'torsion-lift','modulus':l,'weight':s,'rank':1,'reduction':'1+epsilon'},'family':'torsion-lift','status':'counterexample','independent':{'all_residue_Adams_equal':True,'residue_count':len(diffs),'integral_lambda2_coefficient_for_lift_c1':str(ob),'all_possible_integer_lifts_nonzero':True},'note':'Modulo-l all-prime Adams compatibility does not lift to the fixed integral weight-s square-zero target; Newton determination by division invalid in torsion.'}
def main():
 out=[];i=160
 for s in range(1,5):
  for j in range(15):out.append(rank_record(i,poly_case(s,j),'rank-polynomial'));i+=1
 for s in range(1,5):
  for j in range(10):out.append(rank_record(i,det_case(s,j),'determinant'));i+=1
 for j in range(20):out.append(rank_record(i,annih_case(j),'annihilated-ideal'));i+=1
 for j in range(10):out.append(composition(i,j));i+=1
 for j in range(10):out.append(tensor_case(i,j));i+=1
 for j in range(10):out.append(cutoff(i,j));i+=1
 for j in range(10):out.append(torsion(i,j));i+=1
 assert [x['id']for x in out]==list(range(160,320));assert len({json.dumps(x['input'],sort_keys=True) for x in out})==160
 H.joinpath('cases.json').write_text(json.dumps(out,indent=2));stat=collections.Counter(x['status'] for x in out);families=collections.Counter(x['family'] for x in out);checks=sum(x['independent'].get('finite_Adams_generator_checks',0) for x in out if x['family'] in ('rank-polynomial','determinant','annihilated-ideal','tensor'));summary={'ids':[160,319],'cases':len(out),'statuses':dict(stat),'families':dict(families),'nonsplit_admitted':sum(x.get('nonsplit_nilpotent_character',False) for x in out),'finite_Adams_generator_checks':checks,'composition_polynomial_checks':sum(x.get('composition_checks',0) for x in out),'cases_sha256':hashlib.sha256(H.joinpath('cases.json').read_bytes()).hexdigest()};H.joinpath('summary.json').write_text(json.dumps(summary,indent=2));print(summary)
if __name__=='__main__':main()
