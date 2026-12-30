"""Independent exact analytic certificate for all 16B graph maps.

Enumerates only congruence-admissible candidates by row linear congruences,
independent of local template generation; verifies exact CRT rank sets.
No claim of having executed every refused graph individually.
"""
import math,json,hashlib,time,csv,itertools
from pathlib import Path
P=Path(__file__).parent
TOTAL=16_000_000_000
def factors(m):
 out=[]
 for p in range(2,m+1):
  if p*p>m:break
  if m%p==0:
   q=1;e=0
   while m%p==0:m//=p;q*=p;e+=1
   out.append((p,e,q))
 if m>1:out.append((m,1,m))
 return out
def local(p,e,q):
 if p==2 and e==1:return [(a,b,c,d)for a,b,c,d in itertools.product(range(2),repeat=4)if (a*d-b*c)%2]
 out=[]
 for u in range(q):
  if math.gcd(u,q)!=1:continue
  # Different inverse implementation: Python exact modular inverse.
  v=(-pow(u,-1,q))%q
  half=[0,q//2]if p==2 else [0]
  for x,y in itertools.product(half,repeat=2):out.extend([(u,x,y,v),(x,u,v,y)])
 assert len(set(out))==len(out)
 return out
def crt_sets(m):
 f=factors(m);S={(0,0,0,0)}
 for p,e,q in f:
  k=m//q;w=k*pow(k,-1,q)
  S={tuple((x+w*y)%m for x,y in zip(a,b))for a in S for b in local(p,e,q)}
 return S
def rowsolve(m):
 # Independently solve the actual three bilinear congruences:
 # 2 a c = 0, 2 b d = 0, a d + b c = -1 modulo m.
 # c = (m/gcd(2a,m))j, d=(m/gcd(2b,m))k.
 # For each a,b,c solve a*d_step*k = -1-b*c by gcd/Bezout.
 S=set();row_pairs=cc=sol=0
 for a in range(m):
  gc=math.gcd(2*a,m);cs=m//gc
  for b in range(m):
   row_pairs+=1;gd=math.gcd(2*b,m);ds=m//gd
   h=math.gcd(a*ds,m);period=m//h
   assert gd%period==0
   iv=pow((a*ds)//h,-1,period)if period>1 else 0
   for c in range(0,m,cs):
    cc+=1;rhs=-1-b*c
    if rhs%h:continue
    k0=(rhs//h*iv)%period
    for k in range(k0,gd,period):
     d=k*ds;a4=(a,b,c,d)
     assert (2*a*c)%m==0 and (2*b*d)%m==0 and (a*d+b*c+1)%m==0
     assert a4 not in S;S.add(a4);sol+=1
 return S,row_pairs,cc,sol
def rank(a,m):return ((a[0]*m+a[1])*m+a[2])*m+a[3]
def even(a,m):return a[0]*a[2]%m==0 and a[1]*a[3]%m==0
def hash_ranks(S,m):
 h=hashlib.sha256()
 for a in sorted(S):
  h.update(rank(a,m).to_bytes(4,'little'));h.update(bytes([2 if even(a,m)else 1]))
 return h.hexdigest()
def main():
 t=time.monotonic();native={int(r['m']):r for r in csv.DictReader((P/'analytic_fibers.tsv').open(),delimiter='\t')}
 receipt=json.loads((P/'receipt.json').read_text());remaining=TOTAL;rows=[];qtot=btot=0;rp=cp=sol=0;direct_admitted_overlap=0;additional_admitted=0;id_start=0
 for m in range(1,153):
  take=min(remaining,m**4);assert take>0
  # Independent totient by explicit gcd, not factor formula implementation.
  f=factors(m);phi=sum(math.gcd(a,m)==1 for a in range(m))
  q=phi*2**len(f);b=q*next((3 if e==1 else 4 for p,e,_ in f if p==2),1)
  S,rr,cc,ss=rowsolve(m);rp+=rr;cp+=cc;sol+=ss
  C=crt_sets(m);assert C==S and len(S)==b and sum(even(x,m)for x in S)==q
  clip={a for a in S if rank(a,m)<take};qclip=sum(even(a,m)for a in clip);bclip=len(clip)-qclip
  r=native[m];assert (int(r['count_in_domain']),int(r['even']),int(r['bilinear_only']),int(r['nonintegral']))==(take,qclip,bclip,take-len(clip))
  # Independent exact direct-test overlap: high full moduli stride visits
  # distinct rank iff its inverse offset <8192; for low and partial all.
  if m<=64 or take<m**4:overlap=len(clip)
  else:
   step=31627
   while math.gcd(step,m**4)!=1:step+=2
   start=m*m*271%m**4;iv=pow(step,-1,m**4)
   overlap=sum(((rank(a,m)-start)*iv)%m**4<8192 for a in clip)
  direct_admitted_overlap+=overlap;additional_admitted+=len(clip)-overlap
  rows.append({'m':m,'local_case_start':id_start,'local_case_end_inclusive':id_start+take-1,'case_count':take,'even':qclip,'bilinear_only':bclip,'nonintegral':take-len(clip),'full_formula_even':q,'full_formula_bilinear':b,'admitted_rank_sha256':hash_ranks(clip,m),'admitted_matches_in_direct_matrix_tests':overlap,'row_pairs':rr,'candidates_c':cc,'solutions':ss})
  qtot+=qclip;btot+=bclip;remaining-=take;id_start+=take
  if m%20==0:print(m,id_start,rp,cp,time.monotonic()-t,flush=True)
 assert remaining==0 and (qtot,btot,TOTAL-qtot-btot)==(receipt['analytic_counts']['pass_even'],receipt['analytic_counts']['counterexample_bilinear_only'],receipt['analytic_counts']['refused_nonintegral'])
 assert direct_admitted_overlap==receipt['actual_matrix_tests']['pass_even']+receipt['actual_matrix_tests']['counterexample_bilinear_only']
 assert direct_admitted_overlap+additional_admitted==receipt['actual_admitted_literal_basis_tests']
 out={'analytic_cases':TOTAL,'unique_graph_maps':TOTAL,'row_pairs_explicitly_checked':rp,'linear_congruence_candidates_explicitly_checked':cp,'full_admissible_bilinear_maps_generated':sol,'complete_allowed_sets_crt_vs_row_solver':len(rows),'exact_allowed_rank_set_hashes':len(rows),'direct_matrix_tests':receipt['actual_matrix_tests']['n'],'additional_unique_admitted_basis_cases_not_in_direct_tests':additional_admitted,'actual_unique_typed_cases_union':receipt['actual_matrix_tests']['n']+additional_admitted,'actual_unique_even':receipt['analytic_counts']['pass_even'],'actual_unique_bilinear_only':receipt['analytic_counts']['counterexample_bilinear_only'],'actual_unique_refused':receipt['actual_matrix_tests']['refused_nonintegral'],'counts':receipt['analytic_counts'],'seconds':time.monotonic()-t,'failures':0,'rows':rows}
 (P/'analytic-certificate.json').write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items()if k!='rows'},flush=True)
if __name__=='__main__':main()
